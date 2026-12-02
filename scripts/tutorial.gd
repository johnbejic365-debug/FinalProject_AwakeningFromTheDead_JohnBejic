extends Node2D
const GA = preload("res://scripts/game_assets.gd")   # one-stop asset list: edit data/game_assets.tres in the Godot editor
## Stage 1 (Forgotten Graveyard) interactive tutorial.
##
## Runs on NEW GAME, before the player can reach the first enemy:
##   * a Soul Barrier (solid wall) (scenes/props/soul_barrier.tscn) keeps the player in a safe practice zone,
##   * all Stage 1 enemies are frozen and removed from main.enemies (so sword hits and
##     Soul Slash cannot touch them) until the tutorial ends,
##   * a panel (scenes/ui/tutorial_panel.tscn) at the top of the screen teaches one control at a time and only moves on
##     once the player has actually done it.
## Press T at any time to skip. Set TUTORIAL_ENABLED := false in main.gd to turn it off.
## Steps are plain data in _build_steps(): edit the text / targets there.

const HUD_FONT := "res://assets/fonts/DejaVuSerifCondensed-Bold.ttf"
const PanelScene = preload("res://scenes/ui/tutorial_panel.tscn")    # the panel: frame, title, text, hint, progress bar - edit it in the editor
const BarrierScene = preload("res://scenes/props/soul_barrier.tscn")  # the Soul Barrier: glow, sparks, label, collision (its position = where the wall stands; first enemy is at x=380)
const GOLD := "#ffd98a"
const RED := "#e8222e"
const GREEN := "#6dff8a"
const STEP_DONE_DELAY := 0.9                # pause after a step is completed
const END_PANEL_TIME := 5.0                 # how long the "barrier fades" message stays

var main                                    # scripts/main.gd (untyped on purpose)
var player                                  # scripts/player.gd
var held: Array = []                        # enemies frozen until the tutorial ends
var active := false
var finishing := false
var steps: Array = []
var step_i := 0
var progress := 0.0
var done_t := -1.0                          # >= 0 while the "DONE" pause is running
var pending := 0.0                          # short window to confirm a soul skill was cast
var end_t := 0.0
var wall_alpha := 1.0
var last_x := 0.0
var was_floor := true
var prev_state := "free"
var font: Font
var layer: CanvasLayer
var panel: Control
var title_label: RichTextLabel
var body: RichTextLabel
var hint: Label
var bar: ProgressBar
var bar_done: ProgressBar
var barrier: Node2D                         # visual + collision scene; the collision (wall) is removed first, the glow then fades
var wall: StaticBody2D


func begin(main_node, player_node) -> void:
    main = main_node
    player = player_node
    process_mode = Node.PROCESS_MODE_ALWAYS     # we handle pause ourselves (hide the panel)
    position = Vector2.ZERO
    z_index = 4
    font = GA.get_asset(HUD_FONT)
    _build_steps()
    _build_wall()
    _build_ui()
    # hold the stage's enemies back: frozen, and invisible to sword / Soul Slash checks
    for e in main.enemies:
        if is_instance_valid(e):
            held.append(e)
            e.set_physics_process(false)
    main.enemies.clear()
    if not player.swing_started.is_connected(_on_swing):
        player.swing_started.connect(_on_swing)
    last_x = player.global_position.x
    active = true
    _enter_step(0)


# ---------------------------------------------------------------- steps (edit me)
func _k(t: String) -> String:
    return "[color=%s][b]%s[/b][/color]" % [GOLD, t]


func _build_steps() -> void:
    # id: what is detected | target: how much of it is needed
    steps = [
        {"id": "move", "title": "MOVE", "target": 180.0,
         "text": "Walk with " + _k("A") + " / " + _k("D") + " or the Left / Right arrow keys. Your warrior turns to face the way you move."},
        {"id": "run", "title": "RUN", "target": 0.7,
         "text": "Hold " + _k("Ctrl") + " while moving to run. Running is much faster than walking - use it to close gaps or to back away."},
        {"id": "jump", "title": "JUMP", "target": 2.0,
         "text": "Press " + _k("Space") + " to jump. Tap for a short hop, hold for full height. Jump twice to continue."},
        {"id": "dash", "title": "SOUL DASH", "target": 2.0,
         "text": "Press " + _k("Shift") + " to Soul Dash: brief invulnerability, and you slip through arrows. Recharges in half a second."},
        {"id": "light", "title": "SWORD ATTACK", "target": 3.0,
         "text": "Click the " + _k("Left Mouse Button") + " to swing your sword. Fast and reliable; each hit refills a little Soul."},
        {"id": "heavy", "title": "HEAVY ATTACK", "target": 2.0,
         "text": "Press the " + _k("Right Mouse Button") + " for a heavy attack: double damage and reach, but slow and risky. Do not spam it."},
        {"id": "soul_slash", "title": "SOUL SLASH", "target": 1.0,
         "text": "Press " + _k("F") + " for Soul Slash: a spectral blade hitting everything in front of you. Costs 35 Soul (refilled here)."},
        {"id": "guard", "title": "SPECTRAL GUARD", "target": 1.0,
         "text": "Press " + _k("G") + " for Spectral Guard: about 1.4 seconds of invulnerability for 25 Soul. Save it for attacks you cannot dodge."},
        {"id": "recap", "title": "BEFORE YOU GO", "target": 1.0,
         "text": _k("E") + "  talk / collect memory flames     " + _k("Q") + "  potion (+35 HP)\n" \
            + _k("I") + "  inventory     " + _k("M") + "  journal     " + _k("Esc") + "  pause\n" \
            + "Press " + _k("E") + " when you are ready to face the first enemy."},
    ]


# ---------------------------------------------------------------- world: barrier
func _build_wall() -> void:
    barrier = BarrierScene.instantiate()
    add_child(barrier)
    wall = barrier.get_node("Wall") as StaticBody2D


# ---------------------------------------------------------------- UI panel
func _build_ui() -> void:
    layer = PanelScene.instantiate() as CanvasLayer
    add_child(layer)
    panel = layer.get_node("Panel") as Control
    title_label = panel.get_node("Title") as RichTextLabel
    body = panel.get_node("Body") as RichTextLabel
    hint = panel.get_node("Hint") as Label
    bar = panel.get_node("Bar") as ProgressBar
    bar_done = panel.get_node("BarDone") as ProgressBar
    _ignore_mouse(panel)          # clicks must pass through to the sword-attack input


func _title_text(i: int, step_name: String, done: bool) -> String:
    var col: String = GREEN if done else RED
    var s: String = "TUTORIAL %d/%d [color=%s]- %s[/color]" % [i + 1, steps.size(), col, step_name]
    if done:
        s += "  [color=%s]DONE[/color]" % GREEN
    return s


func _ignore_mouse(n: Node) -> void:
    var c: Control = n as Control
    if c:
        c.mouse_filter = Control.MOUSE_FILTER_IGNORE
    for child in n.get_children():
        _ignore_mouse(child)


func _update_bar() -> void:
    ## progress bar under the text (nodes Bar / BarDone in scenes/ui/tutorial_panel.tscn)
    var show_bar := not (steps.is_empty() or finishing)
    var frac := 0.0
    if show_bar:
        var idx: int = mini(step_i, steps.size() - 1)
        if str(steps[idx]["id"]) == "recap":
            show_bar = false                    # that step has no measurable progress
        else:
            var target: float = float(steps[idx]["target"])
            frac = 1.0 if done_t >= 0.0 else clampf(progress / target, 0.0, 1.0)
    bar.visible = show_bar and frac < 1.0
    bar_done.visible = show_bar and frac >= 1.0
    bar.value = frac


# ---------------------------------------------------------------- step flow
func _enter_step(i: int) -> void:
    step_i = i
    progress = 0.0
    done_t = -1.0
    pending = 0.0
    var st: Dictionary = steps[i]
    var id: String = st["id"]
    if id == "soul_slash" or id == "guard":
        player.soul = 100.0         # always enough Soul to practise
    title_label.text = _title_text(i, st["title"], false)
    body.text = st["text"]
    hint.visible = id != "recap"
    panel.modulate.a = 0.0
    var tw := create_tween()
    tw.tween_property(panel, "modulate:a", 1.0, 0.25)
    _update_bar()


func _complete_step() -> void:
    done_t = STEP_DONE_DELAY
    title_label.text = _title_text(step_i, steps[step_i]["title"], true)
    main._play_sfx("pickup.wav")
    _update_bar()


func _process(delta: float) -> void:
    if not active:
        return
    if not is_instance_valid(main) or not is_instance_valid(player):
        abort()
        return
    var blocked: bool = get_tree().paused or main.loading or not main.game_started \
        or main.menu_panel.visible or main.pause_panel.visible or main.inv_panel.visible \
        or main.controls_panel.visible or main.end_panel.visible or main.dialogue_panel.visible
    layer.visible = not blocked
    var px: float = player.global_position.x
    if blocked:
        last_x = px
        return
    var on_floor: bool = player.is_on_floor()
    var pstate: String = str(player.state)
    if finishing:
        wall_alpha = maxf(0.0, wall_alpha - delta * 1.5)
        if is_instance_valid(barrier):
            barrier.modulate.a = wall_alpha
            barrier.visible = wall_alpha > 0.01
        end_t -= delta
        if end_t <= 0.0:
            _close()
    elif done_t >= 0.0:
        done_t -= delta
        if done_t < 0.0:
            if step_i + 1 < steps.size():
                _enter_step(step_i + 1)
            else:
                _finish(false)
    else:
        _check_step(delta, px, on_floor, pstate)
    was_floor = on_floor
    prev_state = pstate
    last_x = px


func _check_step(delta: float, px: float, on_floor: bool, pstate: String) -> void:
    var st: Dictionary = steps[step_i]
    var id: String = st["id"]
    var target: float = float(st["target"])
    match id:
        "move":
            if on_floor and pstate == "free":
                progress += absf(px - last_x)
        "run":
            if on_floor and Input.is_action_pressed("run") and absf(float(player.velocity.x)) > 205.0:
                progress += delta
        "jump":
            if was_floor and not on_floor and float(player.velocity.y) < -150.0:
                progress += 1.0
        "dash":
            if pstate == "dash" and prev_state != "dash":
                progress += 1.0
        "soul_slash":
            if Input.is_action_just_pressed("soul_slash"):
                pending = 0.3
            if pending > 0.0:
                pending -= delta
                if float(player.soul) < 90.0:      # 100 -> 65 once the skill fired
                    progress = target
                    pending = 0.0
        "guard":
            if Input.is_action_just_pressed("spectral_guard"):
                pending = 0.3
            if pending > 0.0:
                pending -= delta
                if float(player.invulnerable) > 1.0:   # the guard sets >= 1.4 s
                    progress = target
                    pending = 0.0
        "recap":
            if Input.is_action_just_pressed("interact"):
                progress = target
        # "light" and "heavy" are counted by _on_swing()
    if progress >= target:
        progress = target
        _complete_step()
    else:
        _update_bar()


func _on_swing(heavy: bool) -> void:
    if not active or finishing or done_t >= 0.0 or step_i >= steps.size():
        return
    var id: String = steps[step_i]["id"]
    if (id == "light" and not heavy) or (id == "heavy" and heavy):
        progress += 1.0
        _update_bar()


# ---------------------------------------------------------------- end / skip / abort
func _finish(skipped: bool) -> void:
    if finishing:
        return
    finishing = true
    if is_instance_valid(wall):
        wall.queue_free()
    wall = null
    _release_enemies()
    if skipped:
        main._message("Tutorial skipped")
        _close()
        return
    end_t = END_PANEL_TIME
    title_label.text = "[color=%s]THE SOUL BARRIER FADES[/color]" % GREEN
    body.text = "A Skeleton waits ahead. An orange flash means a heavy attack is coming: " \
        + _k("Shift") + " dash through it, then strike back. Good luck."
    hint.visible = false
    panel.modulate.a = 1.0
    main._play_sfx("checkpoint.wav")
    main._message("Tutorial complete")
    _update_bar()


func _release_enemies() -> void:
    if is_instance_valid(main):
        for e in held:
            if is_instance_valid(e):
                e.set_physics_process(true)
                main.enemies.append(e)
    held.clear()


func abort() -> void:
    ## Called by main.gd when the area is rebuilt (new game, area change). Gives the enemies back
    ## so main.gd can clean them up normally.
    _release_enemies()
    _close()


func _close() -> void:
    active = false
    if is_instance_valid(player) and player.swing_started.is_connected(_on_swing):
        player.swing_started.disconnect(_on_swing)
    queue_free()


func _exit_tree() -> void:
    if not held.is_empty():
        _release_enemies()


func _unhandled_key_input(event: InputEvent) -> void:
    if not active or finishing:
        return
    if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_T:
        if not get_tree().paused and not main.loading:
            _finish(true)
