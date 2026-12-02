extends Node2D
const GA = preload("res://scripts/game_assets.gd")   # picture comes from data/game_assets.tres (slot: fx_wraith_vortex)
## Wraith spell effects (two modes):
##  CHARGE - a glowing blue orb with orbiting rings and sparks that swells at the Wraith's hands during the wind-up,
##           then flares out as the vortex is released (drawn in code, no picture needed).
##  BURST  - the vortex collapsing at the spot where it hit the player (frames 18-23 of fx_wraith_vortex.png,
##           a 6 x 4 sheet of 256 px frames).

enum Mode { CHARGE, BURST }
const COLUMNS := 6
const ROWS := 4
const BURST_FIRST := 18
const BURST_LAST := 23
const BURST_TIME := 0.32
const RELEASE_TIME := 0.16          # charge orb flare-out after the shot
const FADE_TIME := 0.12             # fade-out when the cast is interrupted
const BURST_SCALE := 0.3            # size of the impact burst (256 px frame x scale)

var mode := Mode.CHARGE
var enemy: Node2D = null
var charge_time := 0.5
var tint := Color(0.42, 0.78, 1.0)   # blue for the Wraith, purple for the Necromancer
var life := 0.0
var fade := -1.0
var _sprite: Sprite2D = null


func setup(owner_enemy: Node2D, charge: float, color: Color = Color(0.42, 0.78, 1.0)) -> void:
    mode = Mode.CHARGE
    enemy = owner_enemy
    charge_time = maxf(charge, 0.05)
    tint = color


func setup_burst() -> void:
    mode = Mode.BURST


func _ready() -> void:
    z_index = 3 if mode == Mode.BURST else 1
    if mode == Mode.BURST:
        var tex = GA.get_asset("res://assets/sprites/fx_wraith_vortex.png")
        if tex is Texture2D:
            _sprite = Sprite2D.new()
            _sprite.texture = tex
            _sprite.hframes = COLUMNS
            _sprite.vframes = ROWS
            _sprite.frame = BURST_FIRST
            _sprite.scale = Vector2.ONE * BURST_SCALE
            add_child(_sprite)
        else:
            queue_free()


func _process(delta: float) -> void:
    life += delta
    if mode == Mode.BURST:
        if _sprite == null:
            return
        var f: float = float(BURST_FIRST) + life / BURST_TIME * float(BURST_LAST - BURST_FIRST + 1)
        if f >= float(BURST_LAST + 1):
            queue_free()
            return
        _sprite.frame = clampi(int(f), BURST_FIRST, BURST_LAST)
        return
    if fade < 0.0 and (enemy == null or not is_instance_valid(enemy) or bool(enemy.is_dead) or str(enemy.state) != "attack"):
        fade = 0.0
    if fade >= 0.0:
        fade += delta
        if fade >= FADE_TIME:
            queue_free()
            return
    elif life >= charge_time + RELEASE_TIME:
        queue_free()
        return
    queue_redraw()


func _draw() -> void:
    if mode != Mode.CHARGE:
        return
    var a := 1.0
    if fade >= 0.0:
        a = 1.0 - fade / FADE_TIME
    var u: float = clampf(life / charge_time, 0.0, 1.0)
    var flare := 1.0
    if life > charge_time:
        var rel: float = (life - charge_time) / RELEASE_TIME
        a *= 1.0 - rel
        flare = 1.0 + 0.8 * rel
    var pulse := 0.5 + 0.5 * sin(life * 22.0)
    var r: float = lerpf(3.0, 10.0, u) * flare + 1.2 * pulse
    var col: Color = tint
    draw_circle(Vector2.ZERO, r * 2.4, Color(col.r, col.g, col.b, 0.10 * a))
    draw_circle(Vector2.ZERO, r * 1.6, Color(col.r, col.g, col.b, 0.24 * a))
    draw_circle(Vector2.ZERO, r, Color(col.r, col.g, col.b, 0.75 * a))
    draw_circle(Vector2.ZERO, r * 0.5, Color(1, 1, 1, 0.95 * a))
    # two thin rings turning in opposite directions, like the ring round the hand in the mockup
    var ring_r: float = r * 1.9 + 3.0
    var spin: float = life * 6.0
    draw_arc(Vector2.ZERO, ring_r, spin, spin + TAU * 0.7, 28, col.lerp(Color.WHITE, 0.45) * Color(1, 1, 1, 0.9 * a), 1.6)
    draw_arc(Vector2.ZERO, ring_r + 3.5, -spin * 1.3, -spin * 1.3 + TAU * 0.5, 24, col.lerp(Color(0.35, 0.3, 1.0), 0.3) * Color(1, 1, 1, 0.7 * a), 1.2)
    # sparks orbiting the orb
    for i in range(6):
        var ang: float = life * 5.0 + float(i) * TAU / 6.0
        var rr: float = ring_r + 4.0 + 3.0 * sin(life * 9.0 + float(i) * 2.0)
        draw_circle(Vector2(cos(ang), sin(ang)) * rr, 1.3, col.lerp(Color.WHITE, 0.7) * Color(1, 1, 1, 0.9 * a))
