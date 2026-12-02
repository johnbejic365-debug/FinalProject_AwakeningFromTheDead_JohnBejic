extends Control
const GA = preload("res://scripts/game_assets.gd")   # one-stop asset list: edit data/game_assets.tres in the Godot editor
## Loading screen for "Awakening From The Dead".
##
## HOW TO EDIT (no coding needed):
##   1. Open  res://scenes/loading_screen.tscn  in the Godot editor.
##   2. Move / scale / replace / hide any node in the 2D view or Scene dock:
##        Background   painted scene incl. the game logo and the empty bar frame (assets/backgrounds/loading_screen.png)
##        Hero         the main character group (Shadow + Glow + HeroSprite) - hidden in the current art, tick Visible to show it
##        Embers       drifting red sparks          MoonGlow / TorchGlow  flickering light
##        Hud          Area name, "LOADING...", the bar, the tip text and the cross divider
##   3. Select the root node "LoadingScreen" to change the settings below in the Inspector.
##   4. Press F6 with this scene open to preview it (it loops).
## Optional nodes (Embers, glows, Hero, ...) can simply be deleted - the script copes with that.
##
## main.gd calls begin() to show the screen and listens for the "finished" signal.

signal finished
## Emitted the moment the fade-out starts (main.gd reveals the title menu underneath so the fade melts into it).
signal fading_out

@export_group("Timing (seconds)")
## How long the progress bar takes when the game is first launched (before the title menu appears).
@export_range(0.2, 15.0, 0.05, "suffix:s") var boot_time := 3.0
## How long the progress bar takes when a game is started / continued.
@export_range(0.2, 15.0, 0.05, "suffix:s") var new_game_time := 2.2
## How long the progress bar takes when moving between areas.
@export_range(0.2, 15.0, 0.05, "suffix:s") var area_change_time := 1.2
## Fade-in at the start (0 = instant cut, recommended so the new area is never glimpsed).
@export_range(0.0, 2.0, 0.05, "suffix:s") var fade_in_time := 0.0
## Fade-out when loading is complete.
@export_range(0.0, 2.0, 0.05, "suffix:s") var fade_out_time := 0.4
## Pause on a full bar before fading out.
@export_range(0.0, 2.0, 0.05, "suffix:s") var hold_when_full := 0.2

@export_group("Music")
## Music played ONLY on the very first loading screen (game launch). Area/new-game loading screens stay silent.
@export var boot_music_path := "res://assets/audio/loading_music.mp3"
@export_range(-40.0, 6.0, 0.5, "suffix:dB") var boot_music_volume_db := -8.0

@export_group("Hero")
## Animation the main character plays: "idle", "walk" or "run" (see Hero/HeroSprite > Sprite Frames).
@export var hero_animation: StringName = &"idle"

@export_group("Text")
## The big caption. Trailing dots are animated.
@export var loading_text := "Loading..."
@export var animate_dots := true
## Show the name of the area being loaded above the caption.
@export var show_area_name := true
## Draw all loading texts in capitals (matches the painted art).
@export var uppercase_text := true
## Lines shown under the bar. The first one is always used the first time.
@export var tips: PackedStringArray = PackedStringArray([
	"Some souls never truly die...",
	"Watch an enemy's wind-up before a heavy attack.",
	"Soul Dash (Shift) grants a moment of invulnerability.",
	"Spectral Guard (G) spends Soul - choose its moment wisely.",
	"Memory fragments decide how your story ends.",
	"Press Q to drink a healing potion.",
	"Every area must be cleared before the way forward opens.",
	"Rest is not the only ending.",
])
## true = random tip each time, false = go through the list in order.
@export var random_tips := true

# Every node is looked up by its unique name (%Name). Optional ones may be deleted in the editor.
@onready var hero: AnimatedSprite2D = get_node_or_null("%HeroSprite")
@onready var hero_glow: Node2D = get_node_or_null("%HeroGlow")
@onready var loading_bar: TextureProgressBar = get_node_or_null("%LoadingBar")
@onready var loading_label: Label = get_node_or_null("%LoadingLabel")
@onready var area_label: Label = get_node_or_null("%AreaLabel")
@onready var tip_label: Label = get_node_or_null("%TipLabel")
@onready var torch_glow: Node2D = get_node_or_null("%TorchGlow")
@onready var moon_glow: Node2D = get_node_or_null("%MoonGlow")

var _tween: Tween
var _t := 0.0
var _tip_index := -1
var _first_show := true
var _preview := false
var _torch_alpha := 1.0
var _torch_scale := Vector2.ONE
var _moon_alpha := 1.0
var _hero_glow_alpha := 1.0
# first-launch (real loading) state
var _boot_active := false
var _boot_paths: Array = []
var _boot_min := 3.0
var _boot_t := 0.0
var _boot_shown := 0.0
var _music: AudioStreamPlayer
var _music_tween: Tween
var _warm: Array = []     # keeps the pre-loaded resources alive so later load() calls are instant


func _ready() -> void:
	if torch_glow:
		_torch_alpha = torch_glow.modulate.a
		_torch_scale = torch_glow.scale
	if moon_glow:
		_moon_alpha = moon_glow.modulate.a
	if hero_glow:
		_hero_glow_alpha = hero_glow.modulate.a
	visible = false
	# Running this scene on its own (F6 in the editor): play a looping preview.
	if get_tree().current_scene == self:
		_preview = true
		finished.connect(_restart_preview)
		begin("Forgotten Graveyard", new_game_time)


## Show the screen and fill the bar over `duration` seconds. Emits `finished` once it has faded out.
func begin(area_name: String = "", duration: float = -1.0, real_loading: bool = false) -> void:
	if duration <= 0.0:
		duration = area_change_time
	_kill_tween()
	_boot_active = false
	_t = 0.0
	if loading_label:
		loading_label.text = _fmt(loading_text)
		loading_label.visible_characters = -1
	if area_label:
		area_label.visible = show_area_name and area_name != ""
		area_label.text = _fmt(area_name)
	if tip_label:
		tip_label.text = _fmt(_next_tip())
	if loading_bar:
		loading_bar.value = loading_bar.min_value
	if hero and hero.sprite_frames and hero.sprite_frames.has_animation(hero_animation):
		hero.play(hero_animation)
	modulate.a = 1.0 if fade_in_time <= 0.0 else 0.0
	visible = true

	if real_loading:
		# the bar is driven by _update_boot() (real progress); the fade-out starts when everything is loaded
		_boot_active = true
		return

	_tween = create_tween()
	if fade_in_time > 0.0:
		_tween.tween_property(self, "modulate:a", 1.0, fade_in_time)
	if loading_bar:
		# an uneven fill feels more like real loading than a straight line
		var marks: Array[float] = [24.0, 41.0, 58.0, 87.0, 100.0]
		var shares: Array[float] = [0.22, 0.20, 0.18, 0.25, 0.15]
		for i in marks.size():
			_tween.tween_property(loading_bar, "value", loading_bar.max_value * marks[i] / 100.0, duration * shares[i]) \
				.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	else:
		_tween.tween_interval(duration)
	_tween.tween_interval(hold_when_full)
	_tween.tween_callback(func(): fading_out.emit())
	_tween.tween_property(self, "modulate:a", 0.0, fade_out_time)
	_tween.tween_callback(_on_done)


## First launch: show the screen and load `paths` on background threads. The bar follows the real progress
## (but never faster than `min_time`), and the screen only fades out once everything is loaded.
func begin_boot(paths: Array, min_time: float = -1.0) -> void:
	_boot_min = maxf(0.2, boot_time if min_time <= 0.0 else min_time)
	_boot_paths.clear()
	for p in paths:
		var path := str(p)
		if path != "" and not _boot_paths.has(path) and ResourceLoader.exists(path):
			if ResourceLoader.load_threaded_request(path) == OK:
				_boot_paths.append(path)
	_boot_t = 0.0
	_boot_shown = 0.0
	begin("", _boot_min, true)
	_start_boot_music()


func _update_boot(delta: float) -> void:
	_boot_t += delta
	var done := 0.0
	var all_done := true
	for p in _boot_paths:
		var prog: Array = []
		var st := ResourceLoader.load_threaded_get_status(p, prog)
		if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			all_done = false
			done += float(prog[0]) if prog.size() > 0 else 0.0
		else:
			done += 1.0   # loaded, failed or missing: nothing left to wait for
	var real := 1.0 if _boot_paths.is_empty() else done / float(_boot_paths.size())
	if _boot_t > _boot_min + 20.0:   # safety net: never hang on the loading screen
		real = 1.0
		all_done = true
	var target := minf(real, clampf(_boot_t / _boot_min, 0.0, 1.0))
	_boot_shown = move_toward(_boot_shown, target, delta * 1.5)
	if loading_bar:
		loading_bar.value = loading_bar.max_value * sin(_boot_shown * PI * 0.5)
	if _boot_shown >= 0.999 and all_done:
		_boot_active = false
		_warm.clear()
		for p in _boot_paths:
			if ResourceLoader.load_threaded_get_status(p) == ResourceLoader.THREAD_LOAD_LOADED:
				var res = ResourceLoader.load_threaded_get(p)
				if res:
					_warm.append(res)
		_finish_sequence()


func _finish_sequence() -> void:
	_kill_tween()
	_tween = create_tween()
	_tween.tween_interval(hold_when_full)
	_tween.tween_callback(func(): fading_out.emit())
	_tween.tween_property(self, "modulate:a", 0.0, fade_out_time)
	_tween.tween_callback(_on_done)


## Hide immediately without emitting `finished` (used when returning to the title screen).
func hide_now() -> void:
	_kill_tween()
	_boot_active = false
	visible = false
	modulate.a = 1.0


func _on_done() -> void:
	visible = false
	modulate.a = 1.0
	finished.emit()


func _start_boot_music() -> void:
	if boot_music_path == "":
		return
	var stream = GA.get_asset(boot_music_path)
	if stream == null:
		return
	_stop_boot_music()
	if "loop" in stream:
		stream.loop = true   # keeps playing on the title menu until the player starts the game
	_music = AudioStreamPlayer.new()
	_music.stream = stream
	_music.volume_db = boot_music_volume_db
	add_child(_music)
	_music.play()


## Called by main.gd when the player presses NEW GAME / CONTINUE.
func stop_boot_music(seconds: float = 0.6) -> void:
	_fade_boot_music(seconds)


func _fade_boot_music(seconds: float) -> void:
	if _music == null or not is_instance_valid(_music):
		return
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	_music_tween = create_tween()
	_music_tween.tween_property(_music, "volume_db", -60.0, maxf(0.05, seconds))
	_music_tween.tween_callback(_stop_boot_music)


func _stop_boot_music() -> void:
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	_music_tween = null
	if _music and is_instance_valid(_music):
		_music.stop()
		_music.queue_free()
	_music = null


func _restart_preview() -> void:
	await get_tree().create_timer(0.8).timeout
	begin("Forgotten Graveyard", new_game_time)


func _kill_tween() -> void:
	if _tween and _tween.is_valid():
		_tween.kill()
	_tween = null


func _fmt(s: String) -> String:
	return s.to_upper() if uppercase_text else s


func _next_tip() -> String:
	if tips.is_empty():
		return ""
	if _first_show:
		_first_show = false
		_tip_index = 0
	elif random_tips and tips.size() > 1:
		var n := _tip_index
		while n == _tip_index:
			n = randi() % tips.size()
		_tip_index = n
	else:
		_tip_index = (_tip_index + 1) % tips.size()
	return tips[_tip_index]


func _process(delta: float) -> void:
	if not visible:
		return
	_t += delta
	if loading_label and animate_dots:
		var base := loading_label.text.rstrip(".").length()
		loading_label.visible_characters = base + int(_t * 2.5) % 4
	if torch_glow:
		var f := 0.8 + 0.12 * sin(_t * 11.0) + 0.08 * sin(_t * 17.3 + 1.7)
		torch_glow.modulate.a = _torch_alpha * f
		torch_glow.scale = _torch_scale * (1.0 + 0.05 * sin(_t * 9.0))
	if moon_glow:
		moon_glow.modulate.a = _moon_alpha * (0.85 + 0.15 * sin(_t * 0.8))
	if hero_glow:
		hero_glow.modulate.a = _hero_glow_alpha * (0.85 + 0.15 * sin(_t * 1.6))
	if _boot_active:
		_update_boot(delta)
