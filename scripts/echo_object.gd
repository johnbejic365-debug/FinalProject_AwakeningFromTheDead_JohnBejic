extends Node2D
## Interactable object: carved pedestal + floating crystal + violet flame (Grave Echo, Memory Shrine,
## Ritual Record, Throne Key, Final Choice).  Scene: scenes/props/echo_object.tscn - open it in the editor and
## change any picture (Texture in the Inspector), move / recolour the nodes, or swap the flame sheet.
## This script only makes the crystal bob, the halo pulse and the three sparks orbit (values below).

@export var bob_height := 2.0       # pixels the crystal rises and falls
@export var bob_speed := 2.0
@export var pulse_speed := 2.4      # speed of the halo pulse
@export var halo_pulse := 0.05      # how much the halo grows / shrinks (0 = no pulse)
@export var spark_radius := Vector2(20.0, 16.0)
@export var spark_speed := 1.3

var _t := 0.0
var _crystal_y := -71.0
@onready var _crystal: Node2D = get_node_or_null("Crystal")
@onready var _glow: Node2D = get_node_or_null("Glow")
@onready var _sparks: Array = [get_node_or_null("Spark1"), get_node_or_null("Spark2"), get_node_or_null("Spark3")]


func _ready() -> void:
    if _crystal: _crystal_y = _crystal.position.y


func _process(delta: float) -> void:
    _t += delta
    var x := global_position.x          # every object has its own phase
    var cy := _crystal_y + sin(_t * bob_speed + x) * bob_height
    if _crystal: _crystal.position.y = floorf(cy)
    if _glow:
        _glow.position.y = cy
        _glow.scale = Vector2.ONE * (1.0 + halo_pulse * (0.5 + 0.5 * sin(_t * pulse_speed + x)))
    for i in range(_sparks.size()):
        var s := _sparks[i] as Control
        if s == null: continue
        var ang := _t * spark_speed + float(i) * 2.1 + x * 0.01
        s.position = Vector2(cos(ang) * spark_radius.x - 1.0, cy + sin(ang * 1.3) * spark_radius.y - 1.0)
        s.modulate.a = 0.5 + 0.4 * sin(_t * 5.0 + float(i))
