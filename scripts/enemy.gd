extends CharacterBody2D
const GA = preload("res://scripts/game_assets.gd")   # one-stop asset list: edit data/game_assets.tres in the Godot editor
## Enemies and the Grave King boss. Uses animated sprite sheets and a small state machine:
## idle -> chase -> attack (wind-up animation, strike at a set moment) -> cooldown; hurt; dead.

signal defeated(reward_xp, reward_coins)

const AnimSprite = preload("res://scripts/anim_sprite.gd")
const Projectile = preload("res://scripts/projectile.gd")
const FxVortex = preload("res://scripts/fx_vortex.gd")   # Wraith spell-cast vortex (slot: fx_wraith_vortex)
const GameData = preload("res://scripts/game_data.gd")   # data/game_config.json overrides the KINDS table below
const GRAVITY := 1500.0

# sheet, hp, dmg, speed, range (melee start distance), cd (cooldown), strike (fraction of the attack
# animation at which the hit lands), xp, coins, cap_r/cap_h (collision), bar_y (health bar height),
# stagger (chance to flinch), ranged + projectile settings.
const KINDS := {
    "Skeleton": {"sheet": "skeleton", "hp": 80, "dmg": 12, "speed": 62.0, "range": 64.0, "cd": 1.0, "strike": 0.4, "xp": 20, "coins": 5, "cap_r": 12.0, "cap_h": 80.0, "bar_y": -120.0, "stagger": 1.0, "ranged": false, "walk": "walk", "lunge": 110.0},
    "Zombie": {"sheet": "zombie", "hp": 54, "dmg": 18, "speed": 36.0, "range": 56.0, "cd": 1.2, "strike": 0.42, "xp": 20, "coins": 5, "cap_r": 13.0, "cap_h": 86.0, "bar_y": -132.0, "stagger": 0.8, "ranged": false, "walk": "walk", "lunge": 150.0},
    "Slime": {"sheet": "slime", "hp": 28, "dmg": 10, "speed": 46.0, "range": 50.0, "cd": 1.1, "strike": 0.56, "xp": 20, "coins": 5, "cap_r": 20.0, "cap_h": 44.0, "bar_y": -78.0, "stagger": 1.0, "ranged": false, "walk": "move", "lunge": 210.0},
    "Ghoul": {"sheet": "ghoul", "hp": 90, "dmg": 15, "speed": 118.0, "range": 66.0, "cd": 0.9, "strike": 0.45, "xp": 20, "coins": 5, "cap_r": 20.0, "cap_h": 56.0, "bar_y": -92.0, "stagger": 1.0, "ranged": false, "walk": "walk", "lunge": 270.0},
    "Bone Archer": {"sheet": "bone_archer", "hp": 66, "dmg": 10, "speed": 44.0, "range": 64.0, "cd": 1.4, "strike": 0.58, "xp": 20, "coins": 5, "cap_r": 12.0, "cap_h": 80.0, "bar_y": -118.0, "stagger": 1.0, "ranged": true, "min_d": 190.0, "max_d": 300.0, "shoot": 380.0, "proj": "arrow", "pspeed": 340.0, "muzzle_x": 54.0, "muzzle_y": -69.0, "walk": "walk", "lunge": 0.0},
    "Wraith": {"sheet": "wraith", "hp": 40, "dmg": 14, "speed": 70.0, "range": 64.0, "cd": 1.6, "strike": 0.54, "xp": 20, "coins": 5, "cap_r": 12.0, "cap_h": 84.0, "bar_y": -136.0, "stagger": 1.0, "ranged": true, "min_d": 120.0, "max_d": 230.0, "shoot": 300.0, "proj": "vortex", "pspeed": 230.0, "muzzle_x": 51.0, "muzzle_y": -65.0, "walk": "walk", "lunge": 0.0},
    "Undead Knight": {"sheet": "undead_knight", "hp": 320, "dmg": 26, "speed": 52.0, "range": 110.0, "cd": 1.1, "strike": 0.66, "xp": 80, "coins": 40, "cap_r": 16.0, "cap_h": 104.0, "bar_y": -150.0, "stagger": 0.1, "ranged": false, "walk": "walk", "lunge": 170.0},
    "Necromancer": {"sheet": "necromancer", "hp": 65, "dmg": 18, "speed": 34.0, "range": 64.0, "cd": 1.8, "strike": 0.83, "xp": 20, "coins": 5, "cap_r": 12.0, "cap_h": 84.0, "bar_y": -135.0, "stagger": 0.7, "ranged": true, "min_d": 170.0, "max_d": 280.0, "shoot": 360.0, "proj": "comet", "pspeed": 210.0, "muzzle_x": 44.0, "muzzle_y": -84.0, "walk": "walk", "lunge": 0.0},
    "Grave King": {"sheet": "grave_king", "hp": 520, "dmg": 28, "speed": 74.0, "range": 100.0, "cd": 0.9, "strike": 0.57, "xp": 65, "coins": 45, "cap_r": 22.0, "cap_h": 120.0, "bar_y": -190.0, "stagger": 0.0, "ranged": false, "walk": "walk", "lunge": 170.0},
}

var enemy_type := "Skeleton"
const VOICE_SOUNDS := {"Zombie": "zombie_groan.wav", "Skeleton": "skeleton_rattle.wav", "Ghoul": "ghoul_growl.wav", "Wraith": "wraith_whisper.mp3", "Necromancer": "necromancer_whisper.mp3", "Slime": "slime_squelch.mp3"}
# Optional per-kind volume offset in dB (the ghoul growl file is louder than the other voice sounds).
const VOICE_VOLUME_DB := {"Ghoul": -6.0, "Wraith": -4.0, "Necromancer": -4.0, "Slime": -3.0}
# Played when the enemy starts an attack (replaces the idle voice sound on attacks for these kinds).
const ATTACK_SOUNDS := {"Zombie": "zombie_attack.wav", "Ghoul": "ghoul_attack.wav", "Wraith": "spell_cast.mp3", "Necromancer": "necromancer_laugh.mp3", "Skeleton": "enemy_sword_slash.mp3", "Undead Knight": "enemy_sword_slash.mp3", "Grave King": "grave_king_attack.mp3"}
# Optional per-kind volume offset in dB for the attack sound.
const ATTACK_VOLUME_DB := {"Ghoul": -3.0, "Wraith": -4.0, "Necromancer": -4.0, "Slime": -3.0, "Skeleton": -6.0, "Undead Knight": -6.0}
# Optional per-kind pitch for the attack sound (the Undead Knight swings the same sword sound a little deeper and heavier).
const ATTACK_PITCH := {"Undead Knight": 0.85}
# Melee kinds whose attack sound plays at the moment the blade swings (the strike), not at the start of the wind-up.
const ATTACK_SOUND_ON_STRIKE := ["Skeleton", "Undead Knight", "Grave King"]
var cfg: Dictionary = {}
var max_health := 40
var health := 40
var damage := 12
var speed := 48.0
var attack_range := 64.0
var detect_range := 460.0
var attack_cd := 0.0
var hurt_timer := 0.0
var flash := 0.0
var facing := -1
var is_dead := false
var boss := false
var boss_phase := 1
var player: Node2D
var world_width := 1800.0
var state := "idle"   # idle, attack, hurt, dead
var attack_t := 0.0
var attack_dur := 0.5
var strike_t := 0.2
var struck := false
var attack_heavy := false
var sprite
var sfx_player: AudioStreamPlayer2D = null   # only for kinds listed in VOICE_SOUNDS
var attack_player: AudioStreamPlayer2D = null   # only for kinds listed in ATTACK_SOUNDS
var sfx_timer := 2.0
var rising := false    # Zombie only: still climbing out of its grave (invulnerable, not attacking, no collision)
var rise_t := 0.0


func setup(kind: String, target: Node2D, is_boss := false) -> void:
    enemy_type = kind
    player = target
    boss = is_boss
    var _kinds: Dictionary = GameData.merged_table("enemies", KINDS)
    cfg = _kinds.get(kind, _kinds["Skeleton"])
    max_health = int(cfg["hp"])
    health = max_health
    damage = int(cfg["dmg"])
    speed = float(cfg["speed"])
    attack_range = float(cfg["range"])
    if boss:
        detect_range = 900.0
    elif bool(cfg["ranged"]):
        detect_range = 560.0
    collision_layer = 4   # enemy
    collision_mask = 1    # world only
    var shape := CollisionShape2D.new()
    var cap := CapsuleShape2D.new()
    cap.radius = float(cfg["cap_r"])
    cap.height = float(cfg["cap_h"])
    shape.shape = cap
    shape.position = Vector2(0, -cap.height * 0.5)
    add_child(shape)
    sprite = AnimSprite.new()
    add_child(sprite)
    sprite.setup(str(cfg["sheet"]), AnimSprite.CHAR_SCALE)
    z_index = 2
    if VOICE_SOUNDS.has(enemy_type):
        sfx_player = AudioStreamPlayer2D.new()
        sfx_player.stream = GA.get_asset("res://assets/audio/" + str(VOICE_SOUNDS[enemy_type]))
        sfx_player.max_distance = 650.0
        sfx_player.volume_db = float(VOICE_VOLUME_DB.get(enemy_type, 0.0))
        sfx_player.position = Vector2(0, -60)
        add_child(sfx_player)
        sfx_timer = randf_range(1.0, 4.0)
    if ATTACK_SOUNDS.has(enemy_type):
        attack_player = AudioStreamPlayer2D.new()
        attack_player.stream = GA.get_asset("res://assets/audio/" + str(ATTACK_SOUNDS[enemy_type]))
        attack_player.max_distance = 650.0
        attack_player.volume_db = float(ATTACK_VOLUME_DB.get(enemy_type, 0.0))
        attack_player.pitch_scale = float(ATTACK_PITCH.get(enemy_type, 1.0))
        attack_player.position = Vector2(0, -60)
        add_child(attack_player)


func _physics_process(delta: float) -> void:
    if not is_on_floor():
        velocity.y = minf(velocity.y + GRAVITY * delta, 900.0)
    else:
        velocity.y = 0.0
    attack_cd = maxf(0.0, attack_cd - delta)
    hurt_timer = maxf(0.0, hurt_timer - delta)
    flash = maxf(0.0, flash - delta)
    if is_dead:
        velocity.x = move_toward(velocity.x, 0.0, 600.0 * delta)
        move_and_slide()
        return
    if boss and boss_phase == 1 and health < max_health / 2:
        boss_phase = 2
    if rising:
        velocity.x = 0.0
        _update_rise(delta)
        move_and_slide()
        return
    if player == null or not is_instance_valid(player):
        velocity.x = 0.0
        sprite.play("idle")
        move_and_slide()
        return
    var dx: float = player.global_position.x - global_position.x
    var dist: float = absf(dx)
    sfx_timer -= delta
    if sfx_player and sfx_timer <= 0.0 and dist <= detect_range and not bool(player.defeated):
        _play_voice()
        sfx_timer = randf_range(6.0, 10.0)
    if state == "hurt":
        velocity.x = move_toward(velocity.x, 0.0, 700.0 * delta)
        if hurt_timer <= 0.0:
            state = "idle"
    elif state == "attack":
        _update_attack(delta)
    else:
        _update_ai(dx, dist, delta)
    global_position.x = clampf(global_position.x, 30.0, world_width - 30.0)
    move_and_slide()
    _update_visuals()


## Zombie "rise from grave": the tombstone / dirt-mound frames of the sheet's "rise" row play once, driven by the physics
## clock (so a frozen enemy, e.g. during the tutorial, stays on the closed grave). While rising it cannot be hit or hit back.
func begin_rise() -> void:
    if not sprite.has_anim("rise"):
        return
    rising = true
    rise_t = 0.0
    state = "rise"
    collision_layer = 0
    if player != null and is_instance_valid(player):
        facing = 1 if player.global_position.x > global_position.x else -1
    sprite.flip_h = facing < 0
    sprite.hold_frame("rise", 0)


func _update_rise(delta: float) -> void:
    rise_t += delta
    var a: Dictionary = sprite.sheet["anims"]["rise"]
    var n: int = int(a["n"])
    var fps: float = float(a["fps"])
    if rise_t >= float(n) / fps:
        rising = false
        state = "idle"
        collision_layer = 4
        attack_cd = 0.5
        sprite.play("idle", true)
        _play_voice()
        return
    if player != null and is_instance_valid(player):
        facing = 1 if player.global_position.x > global_position.x else -1
    sprite.flip_h = facing < 0
    sprite.hold_frame("rise", mini(int(rise_t * fps), n - 1))


## Play a walk/move animation and keep its speed in step with how fast the body really moves.
func _play_move(anim: String, spd: float) -> void:
    sprite.play(anim)
    sprite.speed_scale = clampf(absf(velocity.x) / maxf(spd, 1.0), 0.5, 1.5)


func _update_ai(dx: float, dist: float, delta: float) -> void:
    if bool(player.defeated) or dist > detect_range:
        velocity.x = move_toward(velocity.x, 0.0, 600.0 * delta)
        sprite.play("idle")
        return
    facing = 1 if dx > 0.0 else -1
    var spd: float = speed * (1.35 if (boss and boss_phase == 2) else 1.0)
    var walk_anim := str(cfg["walk"])
    if bool(cfg["ranged"]):
        var min_d: float = float(cfg["min_d"])
        var max_d: float = float(cfg["max_d"])
        if dist > max_d:
            velocity.x = float(facing) * spd
            _play_move(walk_anim, spd)
        elif dist < min_d:
            velocity.x = -float(facing) * spd * 0.8
            _play_move(walk_anim, spd)
        else:
            velocity.x = move_toward(velocity.x, 0.0, 800.0 * delta)
            sprite.play("idle")
        if attack_cd <= 0.0 and dist <= float(cfg["shoot"]):
            _start_attack("attack", false)
    else:
        if dist > attack_range * 0.85:
            velocity.x = float(facing) * spd
            _play_move(walk_anim, spd)
        else:
            velocity.x = move_toward(velocity.x, 0.0, 900.0 * delta)
            sprite.play("idle")
            if attack_cd <= 0.0:
                var heavy: bool = boss and randf() < 0.4
                _start_attack("heavy" if heavy else "attack", heavy)


func _start_attack(anim: String, heavy: bool) -> void:
    state = "attack"
    attack_heavy = heavy
    attack_t = 0.0
    struck = false
    attack_dur = sprite.duration(anim)
    var frac: float = 0.55 if heavy else float(cfg["strike"])
    strike_t = attack_dur * frac
    var cd: float = float(cfg["cd"]) * (0.7 if (boss and boss_phase == 2) else 1.0)
    attack_cd = cd + attack_dur
    velocity.x = 0.0
    sprite.play(anim, true)
    if enemy_type == "Wraith":
        _spawn_charge_orb(Color(0.42, 0.78, 1.0))
    elif enemy_type == "Necromancer":
        _spawn_charge_orb(Color(0.82, 0.38, 1.0))
    if attack_player:
        if sfx_player:
            sfx_player.stop()   # don't layer the idle groan over the attack sound
        if not bool(cfg["ranged"]) and not ATTACK_SOUND_ON_STRIKE.has(enemy_type):
            attack_player.play()   # ranged casters play it at the moment the spell is released (see _shoot)
    else:
        _play_voice()


## Zombie groan / skeleton rattle: skipped if one is already playing so the sound never stacks.
func _play_voice() -> void:
    if sfx_player and not sfx_player.playing:
        sfx_player.play()


func _update_attack(delta: float) -> void:
    attack_t += delta
    # step / lunge forward through the strike so the movement matches the animation
    var lunge: float = float(cfg.get("lunge", 0.0)) * (1.3 if attack_heavy else 1.0)
    if lunge > 0.0 and attack_t >= strike_t - 0.14 and attack_t <= strike_t + 0.08:
        velocity.x = float(facing) * lunge
    else:
        velocity.x = move_toward(velocity.x, 0.0, 1400.0 * delta)
    if not struck and attack_t >= strike_t:
        struck = true
        _strike()
    if attack_t >= attack_dur:
        state = "idle"


func _strike() -> void:
    var dmg: int = damage + (8 if (boss and boss_phase == 2) else 0)
    if attack_heavy:
        dmg = int(float(dmg) * 1.7)
    if bool(cfg["ranged"]):
        _shoot(dmg)
        return
    if attack_player and ATTACK_SOUND_ON_STRIKE.has(enemy_type):
        if enemy_type == "Grave King":
            # basic attack = grave_king_attack.mp3, heavy attack = heavy_attack.mp3
            attack_player.stream = GA.get_asset("res://assets/audio/" + ("heavy_attack.mp3" if attack_heavy else "grave_king_attack.mp3"))
        attack_player.play()   # sword swing sound lands with the blade
    var reach: float = attack_range + (60.0 if attack_heavy else 28.0)
    var dx: float = player.global_position.x - global_position.x
    var in_front: bool = signf(dx) == float(facing) or absf(dx) < 12.0
    if absf(dx) <= reach and in_front and absf(player.global_position.y - global_position.y) < 80.0:
        player.take_damage(dmg, global_position.x)


## Wraith (blue) / Necromancer (purple): a glowing orb with rings swells at the hands / staff tip during the wind-up;
## when it flares out the spell is fired (projectile.gd: kind "vortex" for the Wraith, "comet" for the Necromancer).
func _spawn_charge_orb(color: Color) -> void:
    var fx = FxVortex.new()
    fx.setup(self, strike_t, color)
    add_child(fx)
    fx.position = Vector2(float(facing) * float(cfg["muzzle_x"]), float(cfg["muzzle_y"])) * (sprite.logical_scale / 2.0)


func _shoot(dmg: int) -> void:
    var proj = Projectile.new()
    var origin: Vector2 = global_position + Vector2(float(facing) * float(cfg["muzzle_x"]), float(cfg["muzzle_y"])) * (sprite.logical_scale / 2.0)
    var aim: Vector2 = player.global_position + Vector2(0.0, -42.0)
    var dir: Vector2 = (aim - origin).normalized()
    proj.setup(str(cfg["proj"]), dir * float(cfg["pspeed"]), dmg, player)
    proj.process_mode = Node.PROCESS_MODE_PAUSABLE
    get_parent().add_child(proj)
    proj.global_position = origin
    if str(cfg["proj"]) == "arrow":
        _play_arrow_sound(origin)
    elif attack_player:
        attack_player.play()   # wraith / necromancer spell sound


func _play_arrow_sound(at: Vector2) -> void:
    var path := "res://assets/audio/arrow_shot.mp3"
    var stream = GA.get_asset(path)
    if stream == null:
        return
    var p := AudioStreamPlayer2D.new()
    p.stream = stream
    p.volume_db = -4.0
    p.max_distance = 1200.0
    p.process_mode = Node.PROCESS_MODE_PAUSABLE
    get_parent().add_child(p)
    p.global_position = at
    p.finished.connect(p.queue_free)
    p.play()


func _update_visuals() -> void:
    sprite.flip_h = facing < 0
    if state == "hurt":
        sprite.play("hurt")
    var tint := Color(1, 1, 1, 1)
    if boss and boss_phase == 2:
        tint = Color(1.2, 0.8, 0.8, 1)
    if state == "attack" and attack_heavy and attack_t < strike_t:
        tint = Color(1.5, 1.15, 0.8, 1)   # wind-up warning for the heavy attack
    if flash > 0.0:
        tint = Color(1.8, 1.5, 1.5, 1)
    sprite.modulate = tint


func take_hit(amount: int, source_x: float) -> void:
    if is_dead or rising:
        return
    health -= amount
    flash = 0.12
    var dir: float = signf(global_position.x - source_x)
    if dir == 0.0:
        dir = -float(facing)
    if health <= 0:
        velocity.x = dir * 120.0
        _die()
        return
    var knock: float = 40.0 if boss else 150.0
    if randf() < float(cfg["stagger"]):
        state = "hurt"
        hurt_timer = 0.26
        velocity.x = dir * knock
        sprite.play("hurt", true)
    elif not boss:
        velocity.x = dir * knock * 0.5
    queue_redraw()


func _die() -> void:
    is_dead = true
    if sfx_player:
        sfx_player.stop()
    if attack_player:
        attack_player.stop()
    state = "dead"
    set_deferred("collision_layer", 0)
    sprite.modulate = Color(1, 1, 1, 1)
    sprite.play("death", true)
    defeated.emit(int(cfg["xp"]), int(cfg["coins"]))
    queue_redraw()
    if not boss:
        var tw := create_tween()
        tw.tween_interval(1.2)
        tw.tween_property(sprite, "modulate:a", 0.0, 0.8)
        tw.tween_callback(queue_free)


## Retro pixel-style health bar: dark inset frame, steel border, pointed end caps,
## chunky red fill with a highlight strip, shaded underside and segment ticks.
static func draw_ornate_bar(ci: CanvasItem, center_x: float, y: float, w: float, ratio: float) -> void:
    var h := 10.0
    var x := floorf(center_x - w * 0.5)
    y = floorf(y)
    w = floorf(w)
    var steel := Color(0.58, 0.62, 0.78)
    var steel_dark := Color(0.28, 0.3, 0.42)
    # steel frame + dark inner well
    ci.draw_rect(Rect2(x - 3.0, y - 3.0, w + 6.0, h + 6.0), steel_dark)
    ci.draw_rect(Rect2(x - 2.0, y - 2.0, w + 4.0, h + 4.0), steel)
    ci.draw_rect(Rect2(x - 1.0, y - 1.0, w + 2.0, h + 2.0), Color(0.02, 0.01, 0.03))
    ci.draw_rect(Rect2(x, y, w, h), Color(0.12, 0.02, 0.05))
    # fill
    var fw := floorf(w * clampf(ratio, 0.0, 1.0))
    if fw >= 1.0:
        ci.draw_rect(Rect2(x, y, fw, h), Color(0.66, 0.04, 0.07))
        ci.draw_rect(Rect2(x, y, fw, 3.0), Color(0.96, 0.22, 0.2))
        ci.draw_rect(Rect2(x, y + 3.0, fw, 1.0), Color(0.82, 0.1, 0.12))
        ci.draw_rect(Rect2(x, y + h - 3.0, fw, 3.0), Color(0.38, 0.02, 0.05))
        var tx := x + 10.0
        while tx < x + fw - 1.0:
            ci.draw_rect(Rect2(tx, y, 1.0, h), Color(0.3, 0.0, 0.04, 0.55))
            tx += 10.0
        ci.draw_rect(Rect2(x + fw - 1.0, y, 1.0, h), Color(1.0, 0.55, 0.5))
    # pointed end caps with a red gem
    var cy := y + h * 0.5
    for sgn in [-1.0, 1.0]:
        var ex: float = x - 3.0 if sgn < 0.0 else x + w + 3.0
        ci.draw_colored_polygon(PackedVector2Array([Vector2(ex, cy - 7.0), Vector2(ex + sgn * 7.0, cy), Vector2(ex, cy + 7.0)]), steel_dark)
        ci.draw_colored_polygon(PackedVector2Array([Vector2(ex, cy - 5.0), Vector2(ex + sgn * 5.0, cy), Vector2(ex, cy + 5.0)]), steel)
        ci.draw_rect(Rect2(ex + sgn * 2.0 - 1.0, cy - 1.0, 2.0, 2.0), Color(0.9, 0.1, 0.12))


func _draw() -> void:
    var pts := PackedVector2Array()
    var r: float = float(cfg.get("cap_r", 12.0)) * 2.0
    for i in range(20):
        var a := TAU * float(i) / 20.0
        pts.append(Vector2(cos(a) * r, sin(a) * 6.0))
    draw_colored_polygon(pts, Color(0, 0, 0, 0.3))
    if is_dead:
        return
    if boss or health < max_health:
        var w := 150.0 if boss else 80.0
        var y: float = float(cfg.get("bar_y", -110.0)) * (sprite.logical_scale / 2.0)
        draw_ornate_bar(self, 0.0, y, w, float(health) / float(max_health))
        if boss:
            draw_string(ThemeDB.fallback_font, Vector2(-60.0, y - 8.0), enemy_type.to_upper(), HORIZONTAL_ALIGNMENT_CENTER, 120.0, 14, Color(0.95, 0.85, 0.82))
