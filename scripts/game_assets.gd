extends Resource
## Every sound, music track, background, UI picture, sprite sheet and font the game loads from code, in one place.
## Open  res://data/game_assets.tres  in the Godot editor: each line below is a slot in the Inspector.
## Drag a different file onto a slot (or click the slot > Load) and the game uses it - no code needed.
## An EMPTY slot falls back to the original file in assets/ (so the game never breaks).
## Regenerate this list after adding files:  python3 tools/assets/build_game_assets.py

const DEFAULT_PATH := "res://data/game_assets.tres"
## file stem -> slot name, for names that are not simple (everything else: lower-case stem, symbols become _)
const ALIASES := {"DejaVuSerifCondensed-Bold": "hud_font"}

static var _inst: Resource = null


@export_group("Music and sounds")
@export var arena_ambience: AudioStream
@export var arrow_shot: AudioStream
@export var castle_ambience: AudioStream
@export var cave_ambience: AudioStream
@export var checkpoint: AudioStream
@export var coin_drop: AudioStream
@export var dark_ambience: AudioStream
@export var ending_peaceful_ambience: AudioStream
@export var enemy_defeat: AudioStream
@export var enemy_sword_slash: AudioStream
@export var forest_ambience: AudioStream
@export var ghoul_attack: AudioStream
@export var ghoul_growl: AudioStream
@export var grave_king_attack: AudioStream
@export var graveyard_ambience: AudioStream
@export var heavy_attack: AudioStream
@export var item_pickup: AudioStream
@export var loading_music: AudioStream
@export var magic_cast: AudioStream
@export var necromancer_laugh: AudioStream
@export var necromancer_whisper: AudioStream
@export var pickup: AudioStream
@export var player_death: AudioStream
@export var player_death_voice: AudioStream
@export var player_heavy_attack: AudioStream
@export var skeleton_rattle: AudioStream
@export var slime_squelch: AudioStream
@export var soul_slash: AudioStream
@export var spell_cast: AudioStream
@export var sword_hit: AudioStream
@export var sword_swing: AudioStream
@export var village_ambience: AudioStream
@export var wraith_whisper: AudioStream
@export var zombie_attack: AudioStream
@export var zombie_groan: AudioStream
@export_group("Backgrounds (maps and title)")
@export var abandoned_village: Texture2D
@export var cursed_castle: Texture2D
@export var dark_forest: Texture2D
@export var ending_rest_in_peace: Texture2D
@export var final_arena: Texture2D
@export var forgotten_graveyard: Texture2D
@export var title_screen: Texture2D
@export var underground_cave: Texture2D
@export_group("Pause menu, HUD, plaques and other UI art")
@export var btn_hover: Texture2D
@export var btn_normal: Texture2D
@export var btn_pressed: Texture2D
@export var controls_screen: Texture2D
@export var dialogue_frame: Texture2D
@export var ending_button: Texture2D
@export var ending_frame: Texture2D
@export var hud_hp: Texture2D
@export var hud_hp_fill: Texture2D
@export var hud_icon_coin: Texture2D
@export var hud_icon_potion: Texture2D
@export var hud_icon_soul: Texture2D
@export var hud_icon_xp: Texture2D
@export var hud_top: Texture2D
@export var inventory_frame: Texture2D
@export var pause_btn_hover: Texture2D
@export var pause_btn_normal: Texture2D
@export var pause_title: Texture2D
@export var you_lose: Texture2D
@export_group("Sprites: characters, enemies, NPCs, projectiles, effects")
@export var bone_archer_sheet: Texture2D
@export var elder_marlock_sheet: Texture2D
@export var fx_soul_slash: Texture2D
@export var fx_wraith_vortex: Texture2D
@export var ghoul_sheet: Texture2D
@export var grave_king_sheet: Texture2D
@export var grave_slime_sheet: Texture2D
@export var lysa_sheet: Texture2D
@export var miles_sheet: Texture2D
@export var necromancer_sheet: Texture2D
@export var nino_sheet: Texture2D
@export var projectile_arrow: Texture2D
@export var projectile_orb_blue: Texture2D
@export var projectile_orb_green: Texture2D
@export var projectile_orb_purple: Texture2D
@export var skeleton_sheet: Texture2D
@export var slime_sheet: Texture2D
@export var undead_knight_sheet: Texture2D
@export var undead_warrior_sheet: Texture2D
@export var village_guard_sheet: Texture2D
@export var wraith_sheet: Texture2D
@export var zombie_sheet: Texture2D
@export_group("Font")
@export var hud_font: Font


## The shared settings resource (loaded once).
static func instance() -> Resource:
	if _inst == null and ResourceLoader.exists(DEFAULT_PATH):
		_inst = load(DEFAULT_PATH)
	return _inst

## Use this instead of load() for any res://assets/... file: returns the slot picked in game_assets.tres,
## or the original file when the slot is empty. Returns null if neither exists.
static func get_asset(path: String):
	var stem := path.get_file().get_basename()
	var key: String = ALIASES.get(stem, stem.to_lower())
	var inst := instance()
	if inst != null:
		var v = inst.get(key)
		if v != null:
			return v
	if ResourceLoader.exists(path):
		return load(path)
	return null
