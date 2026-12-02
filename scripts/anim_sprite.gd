extends Sprite2D
const GA = preload("res://scripts/game_assets.gd")   # one-stop asset list: edit data/game_assets.tres in the Godot editor
## Plays animation rows from a sprite sheet described in sprite_defs.gd.
## The character's feet sit exactly on this node's origin, so you can position
## it like a CharacterBody2D's feet and flip it with flip_h without any shift.

const SpriteDefs = preload("res://scripts/sprite_defs.gd")

## ONE place to change how big every character is on screen (1.0 = native pixels of the sheets).
const CHAR_SCALE := 1.25

signal anim_finished(anim_name)

var sheet: Dictionary = {}
var anim_name := ""
var anim_time := 0.0
var finished := false
var speed_scale := 1.0
var logical_scale := 1.0   # on-screen size relative to the original low-res art (used for muzzle/bar offsets)
var holding := false
var _anim: Dictionary = {}


func setup(sheet_id: String, px_scale: float = CHAR_SCALE) -> void:
    sheet = _sheet_from_scene(sheet_id)
    texture = GA.get_asset(str(sheet["path"]))
    hframes = int(sheet["cols"])
    vframes = int(sheet["rows"])
    centered = true
    # sheets are pre-upscaled 2x; "filter": "nearest" in sprite_defs.gd keeps pixel art crisp, otherwise linear keeps edges smooth
    texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if str(sheet.get("filter", "linear")) == "nearest" else CanvasItem.TEXTURE_FILTER_LINEAR
    # a sheet may carry its own "scale" (pixel-art sheets drawn at a different native size)
    var s: float = float(sheet.get("scale", px_scale))
    logical_scale = float(sheet.get("logical_scale", s))   # health-bar / muzzle offsets in enemy.gd are tuned to this
    var up: float = 2.0 if SpriteDefs.UPSCALED_2X else 1.0
    scale = Vector2(s / up, s / up)
    offset = Vector2(float(sheet["fw"]) * 0.5 - float(sheet["cx"]), float(sheet["fh"]) * 0.5 - float(sheet["gy"]))
    play("idle", true)


## If scenes/characters/<sheet_id>.tscn exists, the SpriteFrames edited in the Godot editor (row, frame count, fps, loop of every
## animation) override the values in sprite_defs.gd. Delete the scene (or an animation) to fall back to sprite_defs.gd.
func _sheet_from_scene(sheet_id: String) -> Dictionary:
    var base: Dictionary = SpriteDefs.SHEETS[sheet_id]
    var path := "res://scenes/characters/%s.tscn" % sheet_id
    if not ResourceLoader.exists(path):
        return base
    var packed = load(path)
    if not (packed is PackedScene):
        return base
    var inst: Node = packed.instantiate()
    var result: Dictionary = base.duplicate(true)
    var anim_node := inst.get_node_or_null("Animated") as AnimatedSprite2D
    if anim_node != null and anim_node.sprite_frames != null:
        var sf: SpriteFrames = anim_node.sprite_frames
        var fh: float = float(base["fh"])
        for a in sf.get_animation_names():
            var count: int = sf.get_frame_count(a)
            if count <= 0:
                continue
            var tex = sf.get_frame_texture(a, 0)
            if tex is AtlasTexture:
                result["anims"][str(a)] = {"row": int(round(tex.region.position.y / fh)), "n": count, "fps": sf.get_animation_speed(a), "loop": sf.get_animation_loop(a)}
    inst.free()
    return result


func has_anim(n: String) -> bool:
    return sheet.has("anims") and sheet["anims"].has(n)


func duration(n: String) -> float:
    if not has_anim(n):
        return 0.5
    var a: Dictionary = sheet["anims"][n]
    return float(a["n"]) / float(a["fps"])


func play(n: String, restart: bool = false) -> void:
    if not has_anim(n):
        return
    if n == anim_name and not restart and not holding:
        return
    anim_name = n
    _anim = sheet["anims"][n]
    anim_time = 0.0
    finished = false
    holding = false
    speed_scale = 1.0
    frame_coords = Vector2i(0, int(_anim["row"]))


## Freeze on a single frame of an animation (used for jump rise/apex/fall).
func hold_frame(n: String, idx: int) -> void:
    if not has_anim(n):
        return
    anim_name = n
    _anim = sheet["anims"][n]
    holding = true
    finished = false
    frame_coords = Vector2i(clampi(idx, 0, int(_anim["n"]) - 1), int(_anim["row"]))


func _process(delta: float) -> void:
    if _anim.is_empty() or holding:
        return
    anim_time += delta * speed_scale
    var n: int = int(_anim["n"])
    var idx: int = int(anim_time * float(_anim["fps"]))
    if bool(_anim["loop"]):
        idx = idx % n
    elif idx >= n:
        idx = n - 1
        if not finished:
            finished = true
            anim_finished.emit(anim_name)
    frame_coords = Vector2i(idx, int(_anim["row"]))
