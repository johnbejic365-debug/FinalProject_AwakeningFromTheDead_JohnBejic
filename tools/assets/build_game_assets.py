"""Regenerates scripts/game_assets.gd and data/game_assets.tres (the one-stop asset list shown in the Godot Inspector).
Run from the project root:  python3 tools/assets/build_game_assets.py
Add a new asset by dropping the file into assets/<folder>/ and re-running this script."""
import os, re

GROUPS = [  # (inspector group, folder, godot type, file filter)
    ("Music and sounds", "assets/audio", "AudioStream", lambda n: n != "crow_caw.mp3"),   # crow_caw: set on the Voice node of scenes/props/crow.tscn
    ("Backgrounds (maps and title)", "assets/backgrounds", "Texture2D", lambda n: n != "loading_screen.png"),
    ("Pause menu, HUD, plaques and other UI art", "assets/ui", "Texture2D",
     lambda n: not n.startswith(("loading_", "title_logo", "items_", "echo_", "nameplate_", "eplate", "pause_menu"))),   # echo_*, nameplate_*, eplate: textures live in scenes/props/*.tscn; pause_title, pause_btn_*, inventory_frame, controls_screen, you_lose ARE loaded from code (main.gd) so they get slots
    ("Sprites: characters, enemies, NPCs, projectiles, effects", "assets/sprites", "Texture2D", lambda n: n.endswith(".png") and n not in ("items_sheet.png", "crow_sheet.png", "bat_sheet.png", "echo_glow.png", "flame_blue_sheet.png", "flame_violet_sheet.png")),   # crow/bat/flame/echo sheets: textures of scenes/props/*.tscn (edit them there)
    ("Font", "assets/fonts", "Font", lambda n: True),
]
ALIASES = {"DejaVuSerifCondensed-Bold": "hud_font"}

def prop(stem): return ALIASES.get(stem, re.sub(r"[^a-z0-9_]", "_", stem.lower()))
def pretty(stem): return prop(stem).replace("_", " ").title()

entries = []   # (group, prop, type, path)
for g, folder, typ, flt in GROUPS:
    for n in sorted(os.listdir(folder)):
        if n.endswith((".import", ".txt")) or not flt(n) or os.path.isdir(os.path.join(folder, n)): continue
        stem = os.path.splitext(n)[0]
        entries.append((g, prop(stem), typ, f"res://{folder}/{n}"))

# ---------- scripts/game_assets.gd ----------
gd = ['extends Resource',
 '## Every sound, music track, background, UI picture, sprite sheet and font the game loads from code, in one place.',
 '## Open  res://data/game_assets.tres  in the Godot editor: each line below is a slot in the Inspector.',
 '## Drag a different file onto a slot (or click the slot > Load) and the game uses it - no code needed.',
 '## An EMPTY slot falls back to the original file in assets/ (so the game never breaks).',
 '## Regenerate this list after adding files:  python3 tools/assets/build_game_assets.py', '',
 'const DEFAULT_PATH := "res://data/game_assets.tres"',
 '## file stem -> slot name, for names that are not simple (everything else: lower-case stem, symbols become _)',
 'const ALIASES := {"DejaVuSerifCondensed-Bold": "hud_font"}', '',
 'static var _inst: Resource = null', '', '']
cur = None
for g, p, typ, path in entries:
    if g != cur:
        gd.append(f'@export_group("{g}")'); cur = g
    gd.append(f'@export var {p}: {typ}')
gd += ['', '',
 '## The shared settings resource (loaded once).',
 'static func instance() -> Resource:',
 '\tif _inst == null and ResourceLoader.exists(DEFAULT_PATH):',
 '\t\t_inst = load(DEFAULT_PATH)',
 '\treturn _inst', '',
 '## Use this instead of load() for any res://assets/... file: returns the slot picked in game_assets.tres,',
 '## or the original file when the slot is empty. Returns null if neither exists.',
 'static func get_asset(path: String):',
 '\tvar stem := path.get_file().get_basename()',
 '\tvar key: String = ALIASES.get(stem, stem.to_lower())',
 '\tvar inst := instance()',
 '\tif inst != null:',
 '\t\tvar v = inst.get(key)',
 '\t\tif v != null:',
 '\t\t\treturn v',
 '\tif ResourceLoader.exists(path):',
 '\t\treturn load(path)',
 '\treturn null', '']
open("scripts/game_assets.gd", "w").write("\n".join(gd))

# ---------- data/game_assets.tres (starts with the original files plugged into every slot) ----------
types = {"AudioStream": "AudioStream", "Texture2D": "Texture2D", "Font": "FontFile"}
tres = ['[gd_resource type="Resource" load_steps=%d format=3]' % (len(entries) + 2), '',
        '[ext_resource type="Script" path="res://scripts/game_assets.gd" id="1_script"]']
for i, (g, p, typ, path) in enumerate(entries):
    tres.append(f'[ext_resource type="{types[typ]}" path="{path}" id="{i+2}_{p}"]')
tres += ['', '[resource]', 'script = ExtResource("1_script")']
for i, (g, p, typ, path) in enumerate(entries):
    tres.append(f'{p} = ExtResource("{i+2}_{p}")')
open("data/game_assets.tres", "w").write("\n".join(tres) + "\n")
print(len(entries), "slots")
