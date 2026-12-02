extends Node2D
## Spawner for the ambient bats / crows of one area. Scenes: scenes/props/bats.tscn and scenes/props/crows.tscn.
## main.gd instances the scene for every area (see _spawn_crows / _spawn_bats) and it is removed together with the area.
## Inspector values: which flyer scene to copy, how many per area, extra ones on wide maps, drawing layer.

@export var flyer_scene: PackedScene                                     # scenes/props/bat.tscn or crow.tscn
@export var counts := PackedInt32Array([3, 3, 4, 7, 6, 4])               # per area: graveyard, village, forest, cave, castle, final arena
@export var extra_per_width := 1200.0                                    # +1 flyer for every this many px the map is wider than 1800
@export var layer_z := 4


func setup(area_idx: int, width: float) -> void:
    z_index = layer_z
    if flyer_scene == null or counts.is_empty(): return
    var count: int = counts[clampi(area_idx, 0, counts.size() - 1)]
    count += int(maxf(0.0, width - 1800.0) / extra_per_width)
    for i in count:
        var f := flyer_scene.instantiate()
        add_child(f)
        f.start(width)
