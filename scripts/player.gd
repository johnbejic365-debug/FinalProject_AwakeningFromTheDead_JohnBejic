extends CharacterBody2D
const EnemyBar = preload("res://scripts/enemy.gd")
const SHOW_OVERHEAD_BAR := false   # true = draw the small health bar above the player again (the HUD HP bar top-left is separate)
var bar_hidden := false   # set by main.gd while an [E] prompt / label is showing above the player
## The Undead Warrior. Movement, combat, dodge, health and progression.
## main.gd listens to the signals and applies sword damage to enemies.

signal health_changed(value, maximum)
signal died
signal attacked(pos, facing, heavy)
signal swing_started(heavy)
signal leveled_up(new_level)

const AnimSprite = preload("res://scripts/anim_sprite.gd")
const GameData = preload("res://scripts/game_data.gd")   # data/game_config.json > "player"

var WALK_SPEED := 175.0
var RUN_SPEED := 255.0
var JUMP_VELOCITY := -540.0
var GRAVITY := 1500.0
var MAX_FALL := 900.0
const COYOTE_TIME := 0.10
const JUMP_BUFFER := 0.12
const ATTACK_BUFFER := 0.12
var DASH_SPEED := 470.0
var DASH_TIME := 0.26
var DASH_COOLDOWN := 0.55
var LIGHT_TIME := 0.43
var HEAVY_TIME := 0.73

var max_health := 100:
    set(value):
        max_health = value
        health_changed.emit(health, max_health)
var health := 100:
    set(value):
        health = clampi(value, 0, max_health)
        health_changed.emit(health, max_health)
var attack_power := 18
var defense := 3
var xp := 0
var level := 1
var coins := 0
var potions := 3
var soul := 100.0
var memory_fragments := 0
var defeated := false
var invulnerable := 0.0
var facing := 1

var state := "free"   # free, attack, dash, hurt, dead
var sprite
var coyote := 0.0
var jump_buf := 0.0
var attack_buf := 0.0
var heavy_buf := 0.0
var attack_t := 0.0
var attack_dur := 0.43
var hit_time := 0.15
var hit_done := false
var attack_heavy := false
var attack_cd := 0.0
var dash_t := 0.0
var dash_cd := 0.0
var hurt_t := 0.0
var land_t := 0.0
var was_on_floor := true


func _apply_config() -> void:
    ## Values from data/game_config.json > "player"; missing keys keep the defaults above.
    WALK_SPEED = float(GameData.value("player", "walk_speed", WALK_SPEED))
    RUN_SPEED = float(GameData.value("player", "run_speed", RUN_SPEED))
    JUMP_VELOCITY = float(GameData.value("player", "jump_velocity", JUMP_VELOCITY))
    GRAVITY = float(GameData.value("player", "gravity", GRAVITY))
    MAX_FALL = float(GameData.value("player", "max_fall", MAX_FALL))
    DASH_SPEED = float(GameData.value("player", "dash_speed", DASH_SPEED))
    DASH_TIME = float(GameData.value("player", "dash_time", DASH_TIME))
    DASH_COOLDOWN = float(GameData.value("player", "dash_cooldown", DASH_COOLDOWN))
    LIGHT_TIME = float(GameData.value("player", "light_attack_time", LIGHT_TIME))
    HEAVY_TIME = float(GameData.value("player", "heavy_attack_time", HEAVY_TIME))
    attack_dur = LIGHT_TIME
    max_health = int(GameData.value("player", "max_health", max_health))
    health = max_health
    attack_power = int(GameData.value("player", "attack_power", attack_power))
    defense = int(GameData.value("player", "defense", defense))
    potions = int(GameData.value("player", "potions", potions))
    soul = float(GameData.value("player", "soul", soul))


func _ready() -> void:
    _apply_config()
    collision_layer = 2   # player
    collision_mask = 1    # world only: enemies never block the player
    var shape := CollisionShape2D.new()
    var cap := CapsuleShape2D.new()
    cap.radius = 11.0
    cap.height = 78.0
    shape.shape = cap
    shape.position = Vector2(0, -39)
    add_child(shape)
    sprite = AnimSprite.new()
    add_child(sprite)
    sprite.setup("undead_warrior", AnimSprite.CHAR_SCALE)
    sprite.anim_finished.connect(_on_anim_finished)
    z_index = 3
    health_changed.emit(health, max_health)


func _unhandled_input(event: InputEvent) -> void:
    # Basic attack = left mouse click. Using _unhandled_input means clicks that are
    # consumed by UI (dialogue box, menus, pause) never trigger a sword swing.
    if event.is_action_pressed("attack") and is_physics_processing():
        attack_buf = ATTACK_BUFFER
    # Heavy attack = right mouse click (action "heavy_attack"), buffered the same way.
    if event.is_action_pressed("heavy_attack") and is_physics_processing():
        heavy_buf = ATTACK_BUFFER


func _physics_process(delta: float) -> void:
    attack_buf = maxf(0.0, attack_buf - delta)
    heavy_buf = maxf(0.0, heavy_buf - delta)
    if state == "dead" and not defeated:
        _revive()
    attack_cd = maxf(0.0, attack_cd - delta)
    dash_cd = maxf(0.0, dash_cd - delta)
    invulnerable = maxf(0.0, invulnerable - delta)
    land_t = maxf(0.0, land_t - delta)
    soul = minf(100.0, soul + 1.5 * delta)

    var on_floor := is_on_floor()
    if on_floor:
        coyote = COYOTE_TIME
        if not was_on_floor:
            land_t = 0.08
    else:
        coyote -= delta
    was_on_floor = on_floor

    if state == "dash":
        _dash_step(delta)
    elif state == "attack":
        _attack_step(delta)
    elif state == "hurt":
        _hurt_step(delta)
    elif state == "dead":
        velocity.x = move_toward(velocity.x, 0.0, 700.0 * delta)
        _apply_gravity(delta)
    else:
        _free_step(delta)

    move_and_slide()
    _update_visuals()


func _apply_gravity(delta: float) -> void:
    if not is_on_floor():
        velocity.y = minf(velocity.y + GRAVITY * delta, MAX_FALL)
    elif velocity.y > 0.0:
        velocity.y = 0.0


func _free_step(delta: float) -> void:
    var dir := Input.get_axis("move_left", "move_right")
    var top_speed := RUN_SPEED if Input.is_action_pressed("run") else WALK_SPEED
    var accel := 2600.0 if is_on_floor() else 1500.0
    if dir != 0.0:
        facing = 1 if dir > 0.0 else -1
        velocity.x = move_toward(velocity.x, dir * top_speed, accel * delta)
    else:
        velocity.x = move_toward(velocity.x, 0.0, accel * delta)
    _apply_gravity(delta)
    # jump with buffer + coyote time + variable height
    jump_buf = maxf(0.0, jump_buf - delta)
    if Input.is_action_just_pressed("jump"):
        jump_buf = JUMP_BUFFER
    if jump_buf > 0.0 and coyote > 0.0:
        velocity.y = JUMP_VELOCITY
        jump_buf = 0.0
        coyote = 0.0
    if Input.is_action_just_released("jump") and velocity.y < -180.0:
        velocity.y *= 0.5
    # actions
    if attack_cd <= 0.0:
        if heavy_buf > 0.0:
            heavy_buf = 0.0
            attack_buf = 0.0
            _start_attack(true)
        elif attack_buf > 0.0:
            attack_buf = 0.0
            _start_attack(false)
    if dash_cd <= 0.0 and Input.is_action_just_pressed("dodge"):
        _start_dash()


func _start_attack(heavy: bool) -> void:
    state = "attack"
    attack_heavy = heavy
    attack_t = 0.0
    hit_done = false
    attack_dur = HEAVY_TIME if heavy else LIGHT_TIME
    hit_time = attack_dur * (0.60 if heavy else 0.52)
    sprite.play("heavy" if heavy else "attack", true)
    swing_started.emit(heavy)
    velocity.x = float(facing) * (130.0 if heavy else 90.0)


func _attack_step(delta: float) -> void:
    attack_t += delta
    velocity.x = move_toward(velocity.x, 0.0, 700.0 * delta)
    _apply_gravity(delta)
    if not hit_done and attack_t >= hit_time:
        hit_done = true
        attacked.emit(global_position, facing, attack_heavy)
    if attack_t >= attack_dur:
        state = "free"
        attack_cd = 0.06


func _start_dash() -> void:
    state = "dash"
    dash_t = DASH_TIME
    dash_cd = DASH_COOLDOWN
    invulnerable = maxf(invulnerable, DASH_TIME + 0.08)
    velocity = Vector2(float(facing) * DASH_SPEED, 0.0)
    sprite.play("dash", true)


func _dash_step(delta: float) -> void:
    dash_t -= delta
    velocity.y = 0.0
    velocity.x = float(facing) * DASH_SPEED * clampf(dash_t / DASH_TIME + 0.35, 0.35, 1.0)
    if dash_t <= 0.0:
        state = "free"
        velocity.x *= 0.4


func _hurt_step(delta: float) -> void:
    hurt_t -= delta
    velocity.x = move_toward(velocity.x, 0.0, 500.0 * delta)
    _apply_gravity(delta)
    if hurt_t <= 0.0:
        state = "free"


func take_damage(amount: int, from_x: float = 0.0) -> void:
    if state == "dead" or defeated or invulnerable > 0.0:
        return
    var dmg: int = maxi(1, amount - defense)
    health -= dmg
    if health <= 0:
        _die()
        return
    state = "hurt"
    hurt_t = 0.30
    invulnerable = 0.85
    var dir := signf(global_position.x - from_x)
    if dir == 0.0:
        dir = -float(facing)
    velocity = Vector2(dir * 230.0, -190.0)
    sprite.play("hurt", true)


func _die() -> void:
    state = "dead"
    defeated = true
    velocity.x = 0.0
    sprite.play("death", true)
    died.emit()


func _revive() -> void:
    state = "free"
    velocity = Vector2.ZERO
    invulnerable = 1.5
    sprite.modulate = Color(1, 1, 1, 1)
    sprite.play("idle", true)


func heal(amount: int) -> void:
    health += amount


func gain_xp(amount: int) -> void:
    xp += amount
    var xp_step := int(GameData.value("player", "xp_per_level", 100))
    while xp >= level * xp_step:
        xp -= level * xp_step
        level += 1
        max_health += int(GameData.value("player", "hp_per_level", 10))
        attack_power += int(GameData.value("player", "attack_per_level", 2))
        if level % 2 == 0:
            defense += 1
        health = max_health
        leveled_up.emit(level)


func _on_anim_finished(anim_name: String) -> void:
    pass


func _update_visuals() -> void:
    sprite.flip_h = facing < 0
    if state == "free":
        if not is_on_floor():
            if velocity.y < -120.0:
                sprite.hold_frame("jump", 0)
            elif velocity.y > 120.0:
                sprite.hold_frame("jump", 2)
            else:
                sprite.hold_frame("jump", 1)
        elif land_t > 0.0:
            sprite.hold_frame("jump", 3)
        elif absf(velocity.x) > 20.0:
            if absf(velocity.x) > WALK_SPEED + 30.0:
                sprite.play("run")
                sprite.speed_scale = clampf(absf(velocity.x) / RUN_SPEED, 0.6, 1.2)
            else:
                sprite.play("walk")
                sprite.speed_scale = clampf(absf(velocity.x) / WALK_SPEED, 0.6, 1.2)
        else:
            sprite.play("idle")
    # blink while invulnerable (but stay solid while dashing / dead)
    if invulnerable > 0.0 and state != "dash" and state != "dead":
        sprite.modulate.a = 0.55 if (int(Time.get_ticks_msec() / 70) % 2 == 0) else 1.0
    else:
        sprite.modulate.a = 1.0
    queue_redraw()


func _draw() -> void:
    var pts := PackedVector2Array()
    for i in range(20):
        var a := TAU * float(i) / 20.0
        pts.append(Vector2(cos(a) * 24.0, sin(a) * 6.0))
    draw_colored_polygon(pts, Color(0, 0, 0, 0.32))
    if SHOW_OVERHEAD_BAR and state != "dead" and not bar_hidden:
        EnemyBar.draw_ornate_bar(self, 0.0, -112.0, 80.0, float(health) / float(max_health))
