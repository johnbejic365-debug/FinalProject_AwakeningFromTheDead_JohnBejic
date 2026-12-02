extends Node2D
const GA = preload("res://scripts/game_assets.gd")   # sprites come from data/game_assets.tres (slots: projectile_arrow, projectile_orb_green/blue/purple, fx_wraith_vortex)
const FxVortex = preload("res://scripts/fx_vortex.gd")
const FxArcaneBurst = preload("res://scripts/fx_arcane_burst.gd")

# "vortex" = the Wraith's spinning blue vortex (frames 6-19 of fx_wraith_vortex.png, a 6 x 4 sheet of 256 px frames) with a streak trail.
const VORTEX_FIRST := 6
const VORTEX_FRAMES := 14
const VORTEX_SCALE := Vector2(0.36, 0.27)   # a little wider than tall: the lens shape seen in the mockup
const TRAIL_POINTS := 26
const COMET_TRAIL_POINTS := 32               # the Necromancer's purple comet drags a long flame tail back to his staff
const COMET_HEAD_R := 16.0    # size of the comet head (radius in pixels)
## Arrow / magic orb fired by ranged enemies. Passes through a dodging (invulnerable) player.

var kind := "arrow"
var velocity := Vector2.ZERO
var damage := 10
var target: Node2D
var life := 0.0
var trail: Array = []   # recent world positions, used to draw the streaks behind the vortex
var _sprite: Sprite2D = null   # null = no picture in the slot -> the old hand-drawn shapes in _draw() are used


func setup(k: String, v: Vector2, dmg: int, tgt: Node2D) -> void:
    kind = k
    velocity = v
    damage = dmg
    target = tgt
    z_index = 4
    add_to_group("projectiles")
    if kind == "comet":
        return   # drawn entirely in code (see _draw_comet)
    if kind == "vortex":
        var vtex = GA.get_asset("res://assets/sprites/fx_wraith_vortex.png")
        if vtex is Texture2D:
            _sprite = Sprite2D.new()
            _sprite.texture = vtex
            _sprite.hframes = 6
            _sprite.vframes = 4
            _sprite.frame = VORTEX_FIRST
            _sprite.scale = VORTEX_SCALE
            add_child(_sprite)
            return
        kind = "blue"   # empty slot and no file: use the plain blue orb instead
    if kind == "arrow":
        rotation = v.angle()
    var slot := "projectile_arrow" if kind == "arrow" else "projectile_orb_" + ("green" if kind == "green" else kind)
    var tex = GA.get_asset("res://assets/sprites/" + slot + ".png")
    if tex is Texture2D:
        _sprite = Sprite2D.new()
        _sprite.texture = tex
        _sprite.scale = Vector2(0.5, 0.5)   # art is stored at 2x
        add_child(_sprite)


func _physics_process(delta: float) -> void:
    life += delta
    global_position += velocity * delta
    if life > 3.0 or global_position.x < -60.0 or global_position.x > 1900.0 or global_position.y > 580.0:
        queue_free()
        return
    if kind == "vortex" or kind == "comet":
        trail.push_front(global_position)
        if trail.size() > (COMET_TRAIL_POINTS if kind == "comet" else TRAIL_POINTS):
            trail.pop_back()
    if target != null and is_instance_valid(target):
        var c: Vector2 = target.global_position + Vector2(0.0, -42.0)
        var hit_r: float = 32.0 if kind == "vortex" else (32.0 if kind == "comet" else 26.0)
        if global_position.distance_to(c) < hit_r and float(target.invulnerable) <= 0.0:
            target.take_damage(damage, global_position.x - signf(velocity.x) * 12.0)
            if kind == "vortex":
                _burst()
            elif kind == "comet":
                var bfx = FxArcaneBurst.new()
                get_parent().add_child(bfx)
                bfx.global_position = global_position
            queue_free()
            return
    if kind == "vortex" and _sprite != null:
        _sprite.frame = VORTEX_FIRST + int(life * 18.0) % VORTEX_FRAMES
        var pulse3 := 0.5 + 0.5 * sin(life * 14.0)
        _sprite.scale = VORTEX_SCALE * (1.0 + 0.06 * pulse3)
        queue_redraw()
        return
    if _sprite != null:
        if kind != "arrow":
            var pulse2 := 0.5 + 0.5 * sin(life * 18.0)
            _sprite.scale = Vector2.ONE * (0.5 + 0.06 * pulse2)
        return
    queue_redraw()


## The vortex collapses where it hits (frames 18-23 of the sheet).
func _burst() -> void:
    var fx = FxVortex.new()
    fx.setup_burst()
    get_parent().add_child(fx)
    fx.global_position = global_position


## Energy streaks flowing back from the vortex to where it was cast (like the lightning tail in the mockup).
func _draw_vortex_trail() -> void:
    draw_circle(Vector2.ZERO, 34.0, Color(0.15, 0.4, 1.0, 0.12))
    var n := trail.size()
    if n < 3:
        return
    var dir := velocity.normalized()
    var perp := Vector2(-dir.y, dir.x)
    for s in range(5):
        var pts := PackedVector2Array()
        var cols := PackedColorArray()
        var off: float = float(s - 2) * 7.0
        for i in range(n):
            var k: float = float(i) / float(n - 1)
            var wob: float = sin(life * 26.0 + float(s) * 1.9 + float(i) * 0.8) * 4.0 * k
            var base: Vector2 = (trail[i] as Vector2) - global_position
            pts.append(base + perp * (off * (1.0 - 0.75 * k) + wob))
            cols.append(Color(0.4 + 0.5 * (1.0 - k), 0.75, 1.0, (0.85 - 0.12 * absf(float(s - 2))) * (1.0 - k)))
        draw_polyline_colors(pts, cols, 1.6)


## Purple comet: dark core with a bright rim, a tapering flame tail (3 layers), wavy flame tongues and embers.
func _draw_comet() -> void:
    var dir := velocity.normalized()
    var perp := Vector2(-dir.y, dir.x)
    var n := trail.size()
    draw_circle(Vector2.ZERO, COMET_HEAD_R * 2.6, Color(0.6, 0.15, 0.9, 0.12))
    draw_circle(Vector2.ZERO, COMET_HEAD_R * 1.7, Color(0.75, 0.25, 1.0, 0.22))
    if n >= 3:
        var layers := [[1.05, Color(0.55, 0.12, 0.9), 0.42], [0.72, Color(0.82, 0.32, 1.0), 0.66], [0.38, Color(1.0, 0.8, 1.0), 0.88]]
        for layer in layers:
            var wscale: float = layer[0]
            var c: Color = layer[1]
            var amax: float = layer[2]
            var left := PackedVector2Array()
            var right := PackedVector2Array()
            for i in range(n):
                var k: float = float(i) / float(n - 1)
                var base: Vector2 = (trail[i] as Vector2) - global_position
                var w: float = maxf(0.4, COMET_HEAD_R * wscale * pow(1.0 - k, 0.6) * (1.0 + 0.18 * sin(life * 20.0 + float(i) * 0.7)))
                var ctr: Vector2 = base + perp * (sin(life * 14.0 + float(i) * 0.45) * 5.0 * k)
                left.append(ctr + perp * w)
                right.append(ctr - perp * w)
            var poly := PackedVector2Array()
            var pcols := PackedColorArray()
            for i in range(n):
                poly.append(left[i])
                pcols.append(Color(c.r, c.g, c.b, amax * (1.0 - float(i) / float(n - 1))))
            for i in range(n - 1, -1, -1):
                poly.append(right[i])
                pcols.append(Color(c.r, c.g, c.b, amax * (1.0 - float(i) / float(n - 1))))
            draw_polygon(poly, pcols)
        # thin wavy flame tongues
        for t in range(3):
            var pts := PackedVector2Array()
            var cols := PackedColorArray()
            var off: float = float(t - 1) * 8.0
            for i in range(n):
                var k2: float = float(i) / float(n - 1)
                var b2: Vector2 = (trail[i] as Vector2) - global_position
                pts.append(b2 + perp * (off * (1.0 - 0.5 * k2) + sin(life * 24.0 + float(t) * 2.1 + float(i) * 0.6) * 5.0 * k2))
                cols.append(Color(1.0, 0.6, 1.0, 0.7 * (1.0 - k2)))
            draw_polyline_colors(pts, cols, 1.4)
        # embers drifting off the tail
        for i in range(2, n, 2):
            var k3: float = float(i) / float(n - 1)
            var h: float = float((i * 7919 + int(life * 10.0) * 104729) % 97) / 97.0
            var b3: Vector2 = (trail[i] as Vector2) - global_position
            draw_circle(b3 + perp * ((h - 0.5) * 2.0 * COMET_HEAD_R * (0.4 + k3)) - dir * (h * 6.0), 1.0 + 1.4 * (1.0 - k3), Color(1.0, 0.72, 1.0, 0.8 * (1.0 - k3)))
    # head: bright rim, dark core pushed back, bright leading crescent
    draw_circle(Vector2.ZERO, COMET_HEAD_R, Color(0.9, 0.4, 1.0, 0.95))
    draw_circle(-dir * 2.5, COMET_HEAD_R * 0.72, Color(0.16, 0.04, 0.26))
    draw_arc(Vector2.ZERO, COMET_HEAD_R - 1.0, dir.angle() - 1.2, dir.angle() + 1.2, 16, Color(1.0, 0.88, 1.0, 0.9), 2.0)
    draw_circle(dir * 5.0, 2.0, Color(1, 1, 1, 0.95))


func _draw() -> void:
    if kind == "comet":
        _draw_comet()
        return
    if kind == "vortex" and _sprite != null:
        _draw_vortex_trail()
        return
    if _sprite != null:
        return
    if kind == "arrow":
        draw_line(Vector2(-16, 0), Vector2(6, 0), Color(0.78, 0.7, 0.55), 2.0)
        draw_polygon(PackedVector2Array([Vector2(6, -3), Vector2(13, 0), Vector2(6, 3)]), PackedColorArray([Color(0.75, 0.78, 0.85)]))
        draw_line(Vector2(-16, 0), Vector2(-20, -3), Color(0.8, 0.3, 0.3), 2.0)
        draw_line(Vector2(-16, 0), Vector2(-20, 3), Color(0.8, 0.3, 0.3), 2.0)
        return
    var col := Color(0.5, 1.0, 0.65)
    if kind == "blue":
        col = Color(0.5, 0.85, 1.0)
    elif kind == "purple":
        col = Color(0.82, 0.38, 1.0)   # matches the necromancer's dark-magic burst
    var pulse := 0.5 + 0.5 * sin(life * 18.0)
    draw_circle(Vector2.ZERO, 15.0 + 2.0 * pulse, Color(col.r, col.g, col.b, 0.18))
    draw_circle(Vector2.ZERO, 10.0, Color(col.r, col.g, col.b, 0.4))
    draw_circle(Vector2.ZERO, 6.0, col)
    draw_circle(Vector2(-1, -1), 2.5, Color(1, 1, 1, 0.95))
