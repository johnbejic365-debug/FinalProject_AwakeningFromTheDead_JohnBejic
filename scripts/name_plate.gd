@tool
extends Node2D
## Ornate name plate shown above an NPC / interactable (skull caps + a strip that stretches to fit the name),
## with the [E] prompt plate on top.  Scene: scenes/props/name_plate.tscn - all pieces are normal nodes:
## change the Texture of Left / Band / Right / Notch / EPlate, the colour and font of Title / EKey, or the
## `title` text right here in the Inspector.  main.gd only sets `title` and `show_prompt` while the game runs.

const CAP_W := 47.0         # width of the left skull cap picture
const RIGHT_W := 45.0       # width of the right skull cap picture
const STRIP_H := 39.0
const TOP := -11.0          # top edge of the plate relative to this node
const TEXT_PAD := 8.0

@export var title := "Grave Echo": set = _set_title
@export var show_prompt := false: set = _set_prompt


func _set_title(v: String) -> void:
    title = v
    _layout()


func _set_prompt(v: bool) -> void:
    show_prompt = v
    var e := get_node_or_null("EPlate") as CanvasItem
    if e: e.visible = v


func _ready() -> void:
    _layout()
    _set_prompt(show_prompt)


func _layout() -> void:
    var left := get_node_or_null("Left") as TextureRect
    var band := get_node_or_null("Band") as TextureRect
    var right := get_node_or_null("Right") as TextureRect
    var lbl := get_node_or_null("Title") as Label
    if left == null or band == null or right == null or lbl == null: return
    lbl.text = title
    var font := lbl.get_theme_font("font")
    var fs := lbl.get_theme_font_size("font_size")
    var tw := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
    var strip := maxf(2.0, ceilf(tw) + TEXT_PAD - 43.0)
    var x0 := floorf(-(CAP_W + strip + RIGHT_W) * 0.5)
    left.position = Vector2(x0, TOP); left.size = Vector2(CAP_W, STRIP_H)
    band.position = Vector2(x0 + CAP_W, TOP); band.size = Vector2(strip, STRIP_H)
    right.position = Vector2(x0 + CAP_W + strip, TOP); right.size = Vector2(RIGHT_W, STRIP_H)
