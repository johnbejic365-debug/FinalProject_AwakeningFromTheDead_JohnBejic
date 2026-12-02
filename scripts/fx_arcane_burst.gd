extends Node2D
## Purple burst where the Necromancer's comet hits: a flash, an expanding ring and sparks (drawn in code, no picture needed).

const DURATION := 0.36
const SPARKS := 12

var life := 0.0
var _angles: Array = []
var _speeds: Array = []


func _ready() -> void:
    z_index = 3
    for i in range(SPARKS):
        _angles.append(randf() * TAU)
        _speeds.append(randf_range(26.0, 64.0))


func _process(delta: float) -> void:
    life += delta
    if life >= DURATION:
        queue_free()
        return
    queue_redraw()


func _draw() -> void:
    var u: float = life / DURATION
    var a: float = 1.0 - u
    draw_circle(Vector2.ZERO, lerpf(12.0, 34.0, u), Color(0.65, 0.18, 1.0, 0.28 * a))
    draw_circle(Vector2.ZERO, lerpf(12.0, 3.0, u), Color(1.0, 0.85, 1.0, 0.95 * a))
    draw_arc(Vector2.ZERO, lerpf(6.0, 42.0, 1.0 - a * a), 0.0, TAU, 32, Color(0.88, 0.45, 1.0, 0.9 * a), lerpf(3.5, 1.0, u))
    for i in range(_angles.size()):
        var p := Vector2(cos(float(_angles[i])), sin(float(_angles[i]))) * float(_speeds[i]) * u
        draw_circle(p, 2.2 * a + 0.6, Color(0.95, 0.6, 1.0, a))
