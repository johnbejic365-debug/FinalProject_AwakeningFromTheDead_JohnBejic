extends Node2D
const GA = preload("res://scripts/game_assets.gd")   # picture comes from data/game_assets.tres (slot: fx_soul_slash)
## Short-lived Soul Slash wave effect: an 8-frame blue energy crescent (assets/sprites/fx_soul_slash.png,
## 4 columns x 2 rows, made by tools/assets/build_soul_slash_from_sheet.py). The art bulges LEFT, so it is
## mirrored when the player faces right.

const DURATION := 0.40
const COLS := 4
const ROWS := 2
const SLASH_SCALE := 0.48                    # on-screen size (1.0 = native pixels of a 512px-tall frame)
const ANCHOR := Vector2(380.0, 237.0)        # point of the frame (px, in a 448x512 cell) that sits in front of the player
const CHEST_Y := -75.0                       # height above the player's feet
var facing := 1
var life := 0.0
var _sprite: Sprite2D = null   # null = no picture in the slot -> the old drawn arc in _draw() is used
var _base_scale := 1.0


func _ready() -> void:
    var tex = GA.get_asset("res://assets/sprites/fx_soul_slash.png")
    if tex is Texture2D:
        var cell := Vector2(tex.get_width() / float(COLS), tex.get_height() / float(ROWS))
        var k: float = cell.y / 512.0             # keeps the effect the same size if the sheet is redrawn at another resolution
        _sprite = Sprite2D.new()
        _sprite.texture = tex
        _sprite.hframes = COLS
        _sprite.vframes = ROWS
        _sprite.frame = 0
        _sprite.centered = false
        _sprite.offset = -ANCHOR * k
        _sprite.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
        _base_scale = SLASH_SCALE / k
        add_child(_sprite)
        _apply_frame(0.0)


func _apply_frame(u: float) -> void:
    var n: int = COLS * ROWS
    _sprite.frame = clampi(int(u * float(n)), 0, n - 1)
    var pop: float = 0.88 + 0.12 * minf(1.0, u * 4.0)
    _sprite.position = Vector2(0.0, CHEST_Y)
    _sprite.scale = Vector2(-_base_scale * pop * float(facing), _base_scale * pop)


func _process(delta: float) -> void:
    life += delta
    if life >= DURATION:
        queue_free()
        return
    if _sprite != null:
        _apply_frame(life / DURATION)
        return
    queue_redraw()


func _draw() -> void:
    if _sprite != null:
        return
    var t: float = life / DURATION
    var r: float = 50.0 + 220.0 * t
    var a: float = 1.0 - t
    var pts := PackedVector2Array()
    var steps := 18
    for i in range(steps + 1):
        var ang: float = lerpf(-0.9, 0.9, float(i) / float(steps))
        pts.append(Vector2(cos(ang) * r * float(facing), sin(ang) * r * 0.55 - 40.0))
    draw_polyline(pts, Color(0.55, 0.85, 1.0, a), 6.0 * (1.0 - t) + 1.5)
    draw_polyline(pts, Color(1, 1, 1, a), 2.0)
