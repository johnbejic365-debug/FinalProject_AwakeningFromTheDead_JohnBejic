extends Sprite2D
## One ambient flyer (a bat or a crow). Scenes: scenes/props/bat.tscn and scenes/props/crow.tscn - open one in the editor:
##   * the picture is the node's Texture (a flap-cycle sheet: set Hframes = number of frames, Animation > Frame shows one),
##   * everything below is an Inspector value: size, darkness (far = darker), flight height, speed, flap speed, bobbing,
##   * the crow has a child node `Voice` (AudioStreamPlayer2D = the caw sound, volume, max distance); a bat has none.
## The spawner (scenes/props/bats.tscn / crows.tscn, script ambient_flyers.gd) makes the copies and decides how many.
## The ground is at y~475-490 (per map, see AREA_GROUND_Y in main.gd); keep y_range well above the heads.

@export var size_range := Vector2(0.28, 0.42)       # sprite scale, random per flyer (smaller = looks farther away)
@export var shade_range := Vector2(0.75, 1.0)       # brightness for the smallest..largest (smaller ones are darker)
@export var y_range := Vector2(50.0, 230.0)         # flight band (screen y)
@export var speed_range := Vector2(70.0, 150.0)     # px/second, random per flyer
@export var speed_by_size := Vector2(0.8, 1.0)      # speed multiplier for the smallest..largest flyer
@export var bob_amp_range := Vector2(14.0, 34.0)    # up/down wobble in px
@export var bob_freq_range := Vector2(1.2, 2.4)
@export var flap_fps_range := Vector2(14.0, 20.0)
@export var offscreen_margin := 160.0               # how far past the map edge it flies before coming back from the other side
@export var caw_gap := Vector2(10.0, 25.0)          # seconds between caws (only if there is a Voice child)
@export var caw_max_voices := 2                     # at most this many flyers make noise at the same time
@export var caw_pitch := Vector2(0.9, 1.15)

var world_width := 1800.0
var _active := false
var _dir := 1.0
var _speed := 100.0
var _base_y := 100.0
var _bob_amp := 20.0
var _bob_freq := 1.5
var _phase := 0.0
var _fps := 15.0
var _anim_t := 0.0
var _t := 0.0
var _caw_t := 0.0
@onready var _voice: AudioStreamPlayer2D = get_node_or_null("Voice")


func start(width: float) -> void:
    ## called by the spawner: randomise this flyer and let it fly
    world_width = width
    var size := randf_range(size_range.x, size_range.y)
    scale = Vector2(size, size)
    _dir = 1.0 if randf() < 0.5 else -1.0
    flip_h = _dir < 0.0                                  # the art faces right
    var shade := remap(size, size_range.x, size_range.y, shade_range.x, shade_range.y)
    modulate = Color(shade, shade, shade, 1.0)
    _base_y = randf_range(y_range.x, y_range.y)
    position = Vector2(randf_range(0.0, width), _base_y)
    _speed = randf_range(speed_range.x, speed_range.y) * remap(size, size_range.x, size_range.y, speed_by_size.x, speed_by_size.y)
    _bob_amp = randf_range(bob_amp_range.x, bob_amp_range.y)
    _bob_freq = randf_range(bob_freq_range.x, bob_freq_range.y)
    _phase = randf() * TAU
    _fps = randf_range(flap_fps_range.x, flap_fps_range.y)
    _anim_t = randf() * float(hframes)
    _caw_t = randf_range(1.0, caw_gap.y)
    if _voice: _voice.add_to_group("flyer_voice")
    _active = true


func _process(delta: float) -> void:
    if not _active: return                               # a preview copy in the editor / hidden area just sits there
    if _voice:
        _caw_t -= delta
        if _caw_t <= 0.0:
            _caw_t = randf_range(caw_gap.x, caw_gap.y)
            if not _voice.playing and _voices_playing() < caw_max_voices:
                _voice.pitch_scale = randf_range(caw_pitch.x, caw_pitch.y)   # every flyer sounds a little different
                _voice.play()
    _t += delta
    _anim_t += delta * _fps
    frame = int(_anim_t) % hframes
    var x := position.x + _dir * _speed * delta
    if x > world_width + offscreen_margin:               # leave one side, re-enter from the other (new height)
        x = -offscreen_margin
        _base_y = randf_range(y_range.x, y_range.y)
    elif x < -offscreen_margin:
        x = world_width + offscreen_margin
        _base_y = randf_range(y_range.x, y_range.y)
    position = Vector2(x, _base_y + sin(_t * _bob_freq + _phase) * _bob_amp)


func _voices_playing() -> int:
    var n := 0
    for v in get_tree().get_nodes_in_group("flyer_voice"):
        if (v as AudioStreamPlayer2D).playing: n += 1
    return n
