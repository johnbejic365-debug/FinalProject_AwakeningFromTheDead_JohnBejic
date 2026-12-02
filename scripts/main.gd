extends Node2D
const GA = preload("res://scripts/game_assets.gd")   # one-stop asset list: edit data/game_assets.tres in the Godot editor
const PlayerScript = preload("res://scripts/player.gd")
const EnemyScript = preload("res://scripts/enemy.gd")
const AnimSprite = preload("res://scripts/anim_sprite.gd")
const SlashFx = preload("res://scripts/fx_slash.gd")
const LoadingScene = preload("res://scenes/loading_screen.tscn")
const SpriteDefs = preload("res://scripts/sprite_defs.gd")
const TutorialScript = preload("res://scripts/tutorial.gd")
const GameData = preload("res://scripts/game_data.gd")   # data/game_config.json: area names, enemy pools, NPC / ending text
const CrowsScene = preload("res://scenes/props/crows.tscn")   # ambient crows flying above every map (spawner scene; flyer = scenes/props/crow.tscn)
const BatsScene = preload("res://scenes/props/bats.tscn")     # ambient bats flying across every map (spawner scene; flyer = scenes/props/bat.tscn)
# World props are real scenes now (open them in the editor): flame / echo object / name plate
const MemoryFlameScene = preload("res://scenes/props/memory_flame.tscn")
const EchoObjectScene = preload("res://scenes/props/echo_object.tscn")
const NamePlateScene = preload("res://scenes/props/name_plate.tscn")
const TUTORIAL_ENABLED := true   # Stage 1 interactive tutorial on NEW GAME (scripts/tutorial.gd). Press T in-game to skip.
# Feet line (y) of everything standing on the floor. Every background paints its walkable path at a slightly
# different height, so each area has its own value (index = area_index). GROUND_Y is switched in build_area().
# To nudge characters up/down on one map, change that map's number here (bigger = lower on screen).
const AREA_GROUND_Y := [484.0, 486.0, 488.0, 487.0, 487.0, 486.0]
var GROUND_Y := 484.0
const DEFAULT_AREA_NAMES = ["Forgotten Graveyard","Abandoned Village","Dark Forest","Underground Cave","Cursed Castle","Final Arena"]
const BG_PATHS = [
    "res://assets/backgrounds/forgotten_graveyard.png",
    "res://assets/backgrounds/abandoned_village.png",
    "res://assets/backgrounds/dark_forest.png",
    "res://assets/backgrounds/underground_cave.png",
    "res://assets/backgrounds/cursed_castle.png",
    "res://assets/backgrounds/final_arena.png"
]
# Enemy kinds that can appear in each stage (cycled to fill the stage's quota).
const DEFAULT_ENEMY_POOLS = [
    ["Skeleton","Zombie"],
    ["Zombie","Skeleton","Ghoul"],
    ["Skeleton","Ghoul","Wraith","Zombie"],
    ["Slime","Bone Archer","Ghoul","Necromancer"],
    ["Wraith","Necromancer","Bone Archer"],
    ["Ghoul","Wraith","Necromancer","Bone Archer"]
]
const BASE_ENEMY_COUNT := 6    # (old rule, only used by the unused fallback below)
const ENEMIES_PER_STAGE := 1
# ZOMBIE WAVES: every stage is filled with zombies that climb out of graves (sprites: assets/sprites/zombie_sheet.png, "rise" row).
const ZOMBIES_PER_STAGE := [4, 6, 8, 10, 12, 12]   # total zombies in stage 1 .. 6 (the Final Arena repeats stage 5's 12, then the Grave King)
const ZOMBIES_AT_START := [2, 2, 2, 2, 2, 2]       # how many rise from their graves when the stage begins; each death raises one more
const ZOMBIE_RISE_DELAY := 1.0                      # seconds between a zombie dying and the next grave opening
# NPCs that have a sprite sheet (the others are glowing interactable objects)
const NPC_SHEETS = {
    "Village Guard": "village_guard",
    "Lysa": "lysa",
    "Niño the Merchant": "nino",
    "Elder Marlock": "elder_marlock",
    "Miles the Great": "miles"
}
var area_index := 0
var AREA_NAMES: Array = GameData.value("areas", "names", DEFAULT_AREA_NAMES)
var ENEMY_POOLS: Array = GameData.value("areas", "enemy_pools", DEFAULT_ENEMY_POOLS)
var ENDING_LINES: Array = _ending_from_config()
var world_width := 1800.0
var player: CharacterBody2D
var enemies: Array[Node] = []
var zombie_queue := 0        # zombies of this stage that have not been scheduled to rise yet
var zombie_pending := 0      # zombies scheduled to rise (timer running)
var zombie_spots: Array = [] # grave positions of this stage
var spawn_gen := 0           # bumped on every stage build so stale rise timers do nothing
var npcs: Array[Dictionary] = []
var memory_pickups: Array[Dictionary] = []
var npc_nodes: Array[Node] = []
var bg_nodes: Array[Node] = []
var flags := {"castle_sigil":false,"throne_key":false,"ritual_record":false,"guard_quest":false,"lysa_quest":false,"miles_quest":false,"grave_king_defeated":false}
var fragments := []
var cleared_areas := []
# --- death limit: dying MAX_DEATHS_PER_LEVEL times in one level resets that whole level ---
const MAX_DEATHS_PER_LEVEL := 3                    # deaths allowed before the level restarts
const RESET_PLAYER_STATS_ON_LEVEL_RESET := true    # true: XP / level / coins / potions also go back to how they were when the level was entered
var deaths_in_level := 0                           # deaths since the current level was entered (or last reset)
var _ending_active := false     # Rest In Peace cutscene (ending map + Elder Marlock speaking) is playing
var _ending_ready := false      # true once the map has faded in and the dialogue can be advanced
var _ending_lines: Array = []
var _ending_idx := 0
var _ending_marlock             # AnimSprite of Elder Marlock in the ending scene
const ENDING_MUSIC := "res://assets/audio/ending_peaceful_ambience.mp3"   # plays (looping) from the moment the ending starts; editable slot in data/game_assets.tres
const ENDING_MUSIC_DB := -6.0
var _ending_music_player: AudioStreamPlayer
var _ending_music_tween: Tween
const ENDING_BG := "res://assets/backgrounds/ending_rest_in_peace.png"   # editable slot: data/game_assets.tres > ending_rest_in_peace
const ENDING_FLOOR_Y := 482.0   # y of the characters' feet on the ending map (960x540 screen)
const DEFAULT_ENDING_LINES := [
    "Elder Marlock: You did it, warrior. The Grave King has fallen, and his ritual falls with him.",
    "Elder Marlock: The souls he bound are free at last. The curse that chained you to this world is broken.",
    "Elder Marlock: You carried the burden of the dead further than anyone could ask. Your duty is done.",
    "Elder Marlock: Rest now, brave one. You may finally rest in peace.",
]
var _level_snapshot := {}                          # progress saved when the level was entered; restored by _reset_level()
var boss_spawned := false   # Cursed Castle / Final Arena: the stage boss only appears once every other enemy is defeated
# Stage bosses: area index -> enemy kind (data/game_config.json "enemies"). The Undead Knight guards the Cursed Castle, the Grave King the Final Arena.
const BOSS_BY_AREA := {4: "Undead Knight", 5: "Grave King"}
var paused := false
var game_started := false
var loading := false
var booting := false        # true while the first-launch loading screen is showing (title menu comes after it)
var _title_tween: Tween
var message_time := 0.0
var message_text := ""
var save_path := "user://awakening_save.json"
var ui: CanvasLayer
var hud: Control
var hud_labels := {}
var health_bar: ProgressBar
var hp_draw: Control
var hp_fill_tex: Texture2D
var objective_label: Control      # ornate info bar (enemies left / memories / interact) + area name
var info_labels: Array[Label] = []
var area_label: Label
var message_label: Label
var message_label2: Label
var message_frame: Control
var dialogue_panel: ColorRect
var dialogue_label: Label
var loading_screen   # scenes/loading_screen.tscn (edit the look there)
var menu_panel: ColorRect
var controls_panel: ColorRect   # full-screen painted CONTROLS page (assets/ui/controls_screen.png)
var pause_panel: ColorRect
var inv_panel: ColorRect
var end_panel: ColorRect
var lose_panel: ColorRect      # "YOU LOSE" overlay shown every time the hero dies
var lose_logo: TextureRect
var lose_hint: Label
var _lose_tween: Tween
var title_background: Sprite2D
var floor_body: StaticBody2D        # scene node World/Ground (edit its position / shape in the editor)
var world_background: Sprite2D      # scene node World/Background (texture is swapped per area)
var player_start := Vector2(120,430) # scene node World/PlayerStart (Marker2D)
var exit_x := 1725.0                 # walking past this x moves to the next area (scene node Exit of the area; default world_width-75)
var platform_holder: Node2D
var sfx_players: Array[AudioStreamPlayer] = []
var tutorial   # active scripts/tutorial.gd node (or null)
var sfx_index := 0
var ambience_player: AudioStreamPlayer
var area_sound_players := {}   # area index -> AudioStreamPlayer (each area ambience plays ONLY in its own area)
var _area_sound_tweens := {}
# area index -> [audio file, volume dB].  0 = Forgotten Graveyard, 1 = Abandoned Village, 2 = Dark Forest, 3 = Underground Cave, 4 = Cursed Castle, 5 = Final Arena
const AREA_SOUNDS := {
    0: ["res://assets/audio/graveyard_ambience.mp3", -12.0],
    1: ["res://assets/audio/village_ambience.mp3", -12.0],
    2: ["res://assets/audio/forest_ambience.mp3", -12.0],
    3: ["res://assets/audio/cave_ambience.mp3", -12.0],
    4: ["res://assets/audio/castle_ambience.mp3", -12.0],
    5: ["res://assets/audio/arena_ambience.mp3", -12.0],
}
var _death_voice_player: AudioStreamPlayer   # plays assets/audio/player_death_voice.mp3 (the hero's death cry)
var _death_player: AudioStreamPlayer   # plays assets/audio/player_death.mp3 when the hero dies

func _ready():
    process_mode = Node.PROCESS_MODE_ALWAYS
    randomize()
    RenderingServer.set_default_clear_color(Color.BLACK)   # loading screen fades through black, never grey
    # The world pieces live in scenes/main.tscn so they can be edited in the Godot editor.
    # If a node is missing from the scene, it is created here as a fallback.
    title_background=get_node_or_null("TitleBackground") as Sprite2D
    if title_background==null:
        title_background=Sprite2D.new()
        title_background.texture=GA.get_asset("res://assets/backgrounds/title_screen.png")
        title_background.position=Vector2(480,270)
        var tsz=title_background.texture.get_size()
        var cover=max(960.0/tsz.x,540.0/tsz.y)
        title_background.scale=Vector2(cover,cover)
        title_background.z_index=-30
        add_child(title_background)
    world_background=get_node_or_null("World/Background") as Sprite2D
    if world_background: world_background.visible=false      # build_area() shows it
    floor_body=get_node_or_null("World/Ground") as StaticBody2D
    if floor_body:
        for c in floor_body.get_children():
            if c is CollisionShape2D and c.shape is RectangleShape2D:
                world_width=c.shape.size.x                    # level width = width of the Ground shape
    _set_floor_enabled(false)
    var ps=get_node_or_null("World/PlayerStart")
    if ps:
        player_start=ps.position
        for c in ps.get_children():
            if c is CanvasItem: c.visible=false      # editor-only preview of the player; the game spawns the real one
    var areas_preview=get_node_or_null("World/Areas")
    if areas_preview: areas_preview.visible=false      # the sprite previews are for the editor only; the game spawns the real nodes
    build_ui()
    for i in range(6):
        var sp=AudioStreamPlayer.new()
        add_child(sp)
        sfx_players.append(sp)
    for ai in AREA_SOUNDS.keys():
        var ap=AudioStreamPlayer.new()
        var a_stream=GA.get_asset(AREA_SOUNDS[ai][0])
        if a_stream is AudioStreamMP3: a_stream.loop=true
        ap.stream=a_stream; ap.volume_db=-80.0
        add_child(ap)
        area_sound_players[ai]=ap
    ambience_player=AudioStreamPlayer.new()
    var ambience=GA.get_asset("res://assets/audio/dark_ambience.wav")
    if ambience is AudioStreamWAV:
        ambience.loop_mode=AudioStreamWAV.LOOP_FORWARD
        ambience.loop_begin=0
        var bytes_per_sample=2 if ambience.format==AudioStreamWAV.FORMAT_16_BITS else 1
        var channels=2 if ambience.stereo else 1
        ambience.loop_end=int(ambience.data.size()/(bytes_per_sample*channels))
    ambience_player.stream=ambience; ambience_player.volume_db=-20
    add_child(ambience_player)
    show_title()
    _boot_loading()

func build_ui():
    # UI > Root > HUD / DialoguePanel exist in scenes/main.tscn (editable); the rest is still built here.
    ui=get_node_or_null("UI") as CanvasLayer
    if ui==null:
        ui=CanvasLayer.new()
        add_child(ui)
    var root=ui.get_node_or_null("Root") as Control
    if root==null:
        root=Control.new()
        ui.add_child(root)
        root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
        root.mouse_filter=Control.MOUSE_FILTER_IGNORE
    _build_hud(root)
    var hud_font=GA.get_asset(HUD_FONT)
    # ENEMIES LEFT bar + area name: nodes UI/Root/InfoBar in main.tscn (the ornate frame behind them is still drawn by _draw_banner)
    objective_label=root.get_node_or_null("InfoBar") as Control
    if objective_label:
        var info_fr=objective_label.get_node("Frame") as Control
        info_fr.draw.connect(func(): _draw_banner(info_fr,info_fr.size,Color(0.5,0.55,0.72),Color(0.9,0.1,0.14),false,[168.0,300.0]))
        for nm in ["Seg1","Seg2","Seg3"]: info_labels.append(objective_label.get_node(nm) as Label)
        area_label=objective_label.get_node("AreaLabel") as Label
    else:
        # --- ornate info bar under the HUD: ENEMIES LEFT | MEMORIES | [E] interact ---
        objective_label=Control.new()
        objective_label.position=Vector2(22,124); objective_label.size=Vector2(430,28)
        objective_label.scale=Vector2(0.82,0.82)
        objective_label.mouse_filter=Control.MOUSE_FILTER_IGNORE
        root.add_child(objective_label)
        var info_frame=Control.new()
        info_frame.size=objective_label.size
        info_frame.mouse_filter=Control.MOUSE_FILTER_IGNORE
        info_frame.draw.connect(func(): _draw_banner(info_frame,info_frame.size,Color(0.5,0.55,0.72),Color(0.9,0.1,0.14),false,[168.0,300.0]))
        objective_label.add_child(info_frame)
        var seg_x=[18.0,170.0,302.0]; var seg_w=[146.0,126.0,108.0]
        for k in range(3):
            var l=Label.new()
            l.position=Vector2(seg_x[k],0); l.size=Vector2(seg_w[k],28)
            l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER; l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
            l.mouse_filter=Control.MOUSE_FILTER_IGNORE
            if hud_font: l.add_theme_font_override("font",hud_font)
            l.add_theme_font_size_override("font_size",12)
            l.add_theme_color_override("font_color",Color(0.82,0.85,0.96))
            objective_label.add_child(l)
            info_labels.append(l)
        area_label=Label.new()
        area_label.position=Vector2(4,32); area_label.size=Vector2(420,20)
        area_label.mouse_filter=Control.MOUSE_FILTER_IGNORE
        if hud_font: area_label.add_theme_font_override("font",hud_font)
        area_label.add_theme_font_size_override("font_size",12)
        area_label.add_theme_color_override("font_color",Color(1.0,0.82,0.56))
        area_label.add_theme_color_override("font_outline_color",Color(0,0,0,0.95))
        area_label.add_theme_constant_override("outline_size",3)
        objective_label.add_child(area_label)
    # message banner: UI/Root/Message (+ Frame, Label2) in main.tscn
    message_label=root.get_node_or_null("Message") as Label
    if message_label:
        message_frame=message_label.get_node("Frame") as Control
        message_frame.visible=false
        message_frame.draw.connect(func(): _draw_pixel_banner(message_frame,message_frame.size,Color(0.86,0.1,0.14),Color(0.98,0.2,0.22)))
        message_label2=message_label.get_node("Label2") as Label
    else:
        # --- message banner (red ornate frame, white + gold text) ---
        message_label=Label.new()
        message_label.position=Vector2(160,242); message_label.size=Vector2(640,22)
        message_label.horizontal_alignment=HORIZONTAL_ALIGNMENT_LEFT
        message_label.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
        if hud_font: message_label.add_theme_font_override("font",hud_font)
        message_label.add_theme_font_size_override("font_size",12)
        message_label.add_theme_color_override("font_color",Color(0.84,0.86,0.97))
        message_label.add_theme_color_override("font_outline_color",Color(0,0,0,0.9))
        message_label.add_theme_constant_override("outline_size",4)
        root.add_child(message_label)
        message_frame=Control.new()
        message_frame.show_behind_parent=true
        message_frame.mouse_filter=Control.MOUSE_FILTER_IGNORE
        message_frame.visible=false
        message_frame.draw.connect(func(): _draw_pixel_banner(message_frame,message_frame.size,Color(0.86,0.1,0.14),Color(0.98,0.2,0.22)))
        message_label.add_child(message_frame)
        message_label2=Label.new()
        message_label2.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
        message_label2.size=Vector2(400,22)
        if hud_font: message_label2.add_theme_font_override("font",hud_font)
        message_label2.add_theme_font_size_override("font_size",12)
        message_label2.add_theme_color_override("font_color",Color(1.0,0.78,0.32))
        message_label2.add_theme_color_override("font_outline_color",Color(0,0,0,0.9))
        message_label2.add_theme_constant_override("outline_size",4)
        message_label.add_child(message_label2)
    # title menu: UI/Root/MenuPanel + its 4 buttons (metadata "action" = the function they call)
    menu_panel=root.get_node_or_null("MenuPanel") as ColorRect
    if menu_panel: _wire_buttons(menu_panel)
    else:
        menu_panel=ColorRect.new()
        root.add_child(menu_panel)
        menu_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
        menu_panel.color=Color(0,0,0,0)   # the title art (logo + graveyard) is the background
        # The title art (logo, subtitle, ornate buttons, credit line) is painted into title_screen.png.
        # The buttons below are invisible click areas placed exactly over the painted ones; they glow on hover.
        # Order (top to bottom): NEW GAME, CONTINUE, CONTROLS, QUIT
        _add_title_button(menu_panel,"NEW GAME",Vector2(377,266),start_new_game)
        _add_title_button(menu_panel,"CONTINUE",Vector2(377,320),continue_game)
        _add_title_button(menu_panel,"CONTROLS",Vector2(377,374),show_controls)
        _add_title_button(menu_panel,"QUIT",Vector2(377,429),quit_game)
    loading_screen=LoadingScene.instantiate()
    root.add_child(loading_screen)
    loading_screen.finished.connect(_finish_loading)
    if menu_panel and menu_panel.get_parent()==root: root.move_child(loading_screen,menu_panel.get_index()+1)   # loading screen sits above the title menu, below the pause menu
    # pause menu: UI/Root/PausePanel (Title + 4 buttons)
    pause_panel=root.get_node_or_null("PausePanel") as ColorRect
    if pause_panel: _wire_buttons(pause_panel)
    else:
        pause_panel=ColorRect.new()
        root.add_child(pause_panel)
        pause_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
        pause_panel.color=Color(0.02,0.0,0.04,0.45)   # light veil so the painted scene stays visible behind the menu
        pause_panel.visible=false
        var pause_title=TextureRect.new()
        pause_title.texture=GA.get_asset("res://assets/ui/pause_title.png")
        pause_title.stretch_mode=TextureRect.STRETCH_KEEP
        pause_title.mouse_filter=Control.MOUSE_FILTER_IGNORE
        pause_title.position=Vector2(198,34)
        pause_panel.add_child(pause_title)
        _add_pause_button(pause_panel,"RESUME",Vector2(362,226),toggle_pause)
        _add_pause_button(pause_panel,"SAVE GAME",Vector2(362,284),save_game)
        _add_pause_button(pause_panel,"CONTROLS",Vector2(362,342),show_controls)
        _add_pause_button(pause_panel,"MAIN MENU",Vector2(362,400),show_title)
    # inventory: UI/Root/InventoryPanel (Frame, labels, BtnClose)
    inv_panel=root.get_node_or_null("InventoryPanel") as ColorRect
    if inv_panel: _wire_buttons(inv_panel)
    else:
        # Inventory: ornate gothic frame cut from the painted mockup (assets/ui/inventory_frame.png, 1016x696 art
        # shown at INV_K = 585x401). The sword slot, icons, divider lines and the red CLOSE plate are painted in;
        # every word is a real Label below, so it can be edited / moved in code. Rebuild the art with
        # tools/hud/make_inventory_frame_v2.py. The panel sits under the HUD info bar (it does not cover it).
        const INV_K := 0.576
        inv_panel=ColorRect.new()
        inv_panel.size=Vector2(1016.0,696.0)*INV_K; inv_panel.position=Vector2(187,110)
        inv_panel.color=Color(0,0,0,0); inv_panel.visible=false
        root.add_child(inv_panel)
        var iframe=TextureRect.new()
        iframe.texture=GA.get_asset("res://assets/ui/inventory_frame.png")
        iframe.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
        iframe.stretch_mode=TextureRect.STRETCH_SCALE
        iframe.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
        iframe.size=inv_panel.size
        iframe.mouse_filter=Control.MOUSE_FILTER_IGNORE
        inv_panel.add_child(iframe)
        var ifont=GA.get_asset(HUD_FONT)
        var silver=Color(0.86,0.88,0.95)
        _inv_label(inv_panel,ifont,"INVENTORY / CHARACTER",Vector2(245,98)*INV_K,Vector2(530,40)*INV_K,22,silver,HORIZONTAL_ALIGNMENT_CENTER)
        _inv_label(inv_panel,ifont,"Rusted Sword",Vector2(385,190)*INV_K,Vector2(420,56)*INV_K,25,Color(0.92,0.08,0.12),HORIZONTAL_ALIGNMENT_LEFT)
        _inv_label(inv_panel,ifont,"Worn down by time, but still reliable.",Vector2(385,278)*INV_K,Vector2(520,40)*INV_K,14,silver,HORIZONTAL_ALIGNMENT_LEFT)
        _inv_label(inv_panel,ifont,"Health potions heal 35 HP",Vector2(445,329)*INV_K,Vector2(480,40)*INV_K,14,silver,HORIZONTAL_ALIGNMENT_LEFT)
        _inv_label(inv_panel,ifont,"Coins buy supplies from Niño",Vector2(445,369)*INV_K,Vector2(480,40)*INV_K,14,silver,HORIZONTAL_ALIGNMENT_LEFT)
        var isoul=_inv_label(inv_panel,ifont,"Soul skills: Soul Slash (F), Spectral Guard (G), Soul Dash (Shift)",Vector2(445,434)*INV_K,Vector2(490,80)*INV_K,14,silver,HORIZONTAL_ALIGNMENT_LEFT)
        isoul.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
        isoul.vertical_alignment=VERTICAL_ALIGNMENT_TOP
        isoul.add_theme_constant_override("line_spacing",4)
        # CLOSE: the red plate is painted in the frame; this transparent button sits on it (lights up on hover)
        var iclose=Button.new()
        iclose.position=Vector2(300,540)*INV_K; iclose.size=Vector2(420,72)*INV_K
        iclose.text="CLOSE [I]"; iclose.focus_mode=Control.FOCUS_NONE
        if ifont: iclose.add_theme_font_override("font",ifont)
        iclose.add_theme_font_size_override("font_size",21)
        iclose.add_theme_color_override("font_color",silver)
        iclose.add_theme_color_override("font_hover_color",Color(1,1,1))
        iclose.add_theme_color_override("font_pressed_color",Color(1.0,0.7,0.7))
        iclose.add_theme_color_override("font_outline_color",Color(0.05,0,0.02))
        iclose.add_theme_constant_override("outline_size",4)
        var sb_clear=StyleBoxEmpty.new()
        var sb_hover=StyleBoxFlat.new(); sb_hover.bg_color=Color(1,0.3,0.3,0.14); sb_hover.set_corner_radius_all(6)
        var sb_press=StyleBoxFlat.new(); sb_press.bg_color=Color(1,0.3,0.3,0.28); sb_press.set_corner_radius_all(6)
        iclose.add_theme_stylebox_override("normal",sb_clear)
        iclose.add_theme_stylebox_override("hover",sb_hover)
        iclose.add_theme_stylebox_override("pressed",sb_press)
        iclose.pressed.connect(toggle_inventory)
        inv_panel.add_child(iclose)
    end_panel=root.get_node_or_null("EndPanel") as ColorRect     # the ending text is added to it when an ending is reached
    if end_panel:
        end_panel.visible=false
    else:
        end_panel=ColorRect.new()
        root.add_child(end_panel)
        end_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
        end_panel.color=Color(0.01,0.015,0.03,0.97); end_panel.visible=false
    _build_lose_panel(root)
    # The dialogue box is created LAST so it always draws above the menu / pause / end panels.
    dialogue_panel=root.get_node_or_null("DialoguePanel") as ColorRect
    if dialogue_panel:
        # editable version lives in main.tscn: UI/Root/DialoguePanel (frame art + Text label)
        dialogue_label=dialogue_panel.get_node("Text") as Label
        dialogue_panel.visible=false
        dialogue_panel.gui_input.connect(_on_dialogue_gui_input)
        root.move_child(dialogue_panel,-1)    # draw above the menu / pause / end panels
    else:
        # Ornate gothic frame (assets/ui/dialogue_frame.png, 926x309) with the text inside its dark panel.
        # Sits under the HUD info bar (like the mockup) instead of covering it.
        var dk:=DLG_W/926.0
        dialogue_panel=ColorRect.new()
        dialogue_panel.size=Vector2(DLG_W,309.0*dk)
        dialogue_panel.position=Vector2((960.0-DLG_W)/2.0,DLG_Y)
        dialogue_panel.color=Color(0,0,0,0)          # the frame art is the background; the ColorRect only catches clicks
        dialogue_panel.visible=false
        dialogue_panel.gui_input.connect(_on_dialogue_gui_input)
        root.add_child(dialogue_panel)
        var dframe=TextureRect.new()
        dframe.texture=GA.get_asset("res://assets/ui/dialogue_frame.png")
        dframe.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
        dframe.stretch_mode=TextureRect.STRETCH_SCALE
        dframe.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
        dframe.size=dialogue_panel.size
        dframe.mouse_filter=Control.MOUSE_FILTER_IGNORE
        dialogue_panel.add_child(dframe)
        dialogue_label=Label.new()
        # dark interior of the frame = x 138..808, y 91..255 in the art
        dialogue_label.position=Vector2(138.0,91.0)*dk+Vector2(8,4)
        dialogue_label.size=Vector2(670.0,164.0)*dk-Vector2(16,8)
        dialogue_label.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
        dialogue_label.clip_text=true
        dialogue_label.mouse_filter=Control.MOUSE_FILTER_IGNORE
        if hud_font: dialogue_label.add_theme_font_override("font",hud_font)
        dialogue_label.add_theme_font_size_override("font_size",13)
        dialogue_label.add_theme_constant_override("line_spacing",3)
        dialogue_label.add_theme_color_override("font_color",Color(0.86,0.87,0.98))
        dialogue_label.add_theme_color_override("font_outline_color",Color(0.02,0.0,0.06,0.95))
        dialogue_label.add_theme_constant_override("outline_size",3)
        dialogue_panel.add_child(dialogue_label)
    # painted CONTROLS page: UI/Root/ControlsPanel (+ Art). Moved last so it draws above the menus.
    controls_panel=root.get_node_or_null("ControlsPanel") as ColorRect
    if controls_panel:
        controls_panel.visible=false
        controls_panel.gui_input.connect(_on_controls_gui_input)
        root.move_child(controls_panel,-1)
    else:
        # Painted CONTROLS page. Created after everything else so it draws above the title menu and the pause menu.
        controls_panel=ColorRect.new()
        controls_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
        controls_panel.color=Color(0,0,0,1)
        controls_panel.visible=false
        controls_panel.gui_input.connect(_on_controls_gui_input)
        root.add_child(controls_panel)
        var controls_art=TextureRect.new()
        controls_art.texture=GA.get_asset("res://assets/ui/controls_screen.png")
        controls_art.mouse_filter=Control.MOUSE_FILTER_IGNORE
        controls_art.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
        controls_art.stretch_mode=TextureRect.STRETCH_SCALE
        controls_art.position=Vector2(0,0)
        controls_art.size=Vector2(960,585)   # art is 1606x979: fit to the width, top-aligned (only empty ground is cut at the bottom)
        controls_panel.add_child(controls_art)

func _on_controls_gui_input(event):
    if event is InputEventMouseButton and event.pressed:
        controls_panel.visible=false

func _on_dialogue_gui_input(event):
    if event is InputEventMouseButton and event.pressed:
        if _ending_active:
            _advance_ending_dialogue(); return
        if player and is_instance_valid(player) and player.defeated: return
        dialogue_panel.visible=false

func _add_title_button(parent, caption, pos, action):
    var b=Button.new(); b.text=""; b.tooltip_text=caption
    b.position=pos; b.size=Vector2(206,43)
    b.focus_mode=Control.FOCUS_NONE
    b.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
    var normal=StyleBoxEmpty.new()
    var hover=StyleBoxFlat.new()
    hover.bg_color=Color(1.0,0.25,0.25,0.14); hover.border_color=Color(1.0,0.35,0.35,0.9)
    hover.set_border_width_all(2); hover.set_corner_radius_all(3)
    var pressed=StyleBoxFlat.new()
    pressed.bg_color=Color(1.0,0.2,0.2,0.30); pressed.border_color=Color(1.0,0.5,0.5,1.0)
    pressed.set_border_width_all(2); pressed.set_corner_radius_all(3)
    b.add_theme_stylebox_override("normal",normal)
    b.add_theme_stylebox_override("hover",hover)
    b.add_theme_stylebox_override("pressed",pressed)
    b.add_theme_stylebox_override("focus",normal)
    b.pressed.connect(action)
    parent.add_child(b)
    return b

func _add_button(parent, caption, pos, btn_size, action):
    var b=Button.new(); b.text=caption; b.position=pos; b.size=btn_size
    b.focus_mode=Control.FOCUS_NONE
    b.add_theme_font_size_override("font_size",17)
    b.add_theme_color_override("font_color",Color(0.86,0.87,0.95))
    b.add_theme_color_override("font_hover_color",Color(1.0,0.86,0.86))
    b.add_theme_color_override("font_pressed_color",Color(1.0,0.55,0.55))
    b.add_theme_color_override("font_outline_color",Color(0.05,0.0,0.05))
    b.add_theme_constant_override("outline_size",4)
    b.add_theme_stylebox_override("normal",_button_style("res://assets/ui/btn_normal.png"))
    b.add_theme_stylebox_override("hover",_button_style("res://assets/ui/btn_hover.png"))
    b.add_theme_stylebox_override("pressed",_button_style("res://assets/ui/btn_pressed.png"))
    b.pressed.connect(action)
    parent.add_child(b)
    return b

## Pause-menu button: painted gothic frame (steel normal, glowing red on hover / press), matches the pause mockup.
func _add_pause_button(parent, caption, pos, action):
    var b=Button.new(); b.text=caption; b.position=pos; b.size=Vector2(236,58)
    b.focus_mode=Control.FOCUS_NONE
    b.add_theme_font_size_override("font_size",19)
    b.add_theme_color_override("font_color",Color(0.80,0.78,0.95))
    b.add_theme_color_override("font_hover_color",Color(1.0,0.86,0.9))
    b.add_theme_color_override("font_pressed_color",Color(1.0,0.6,0.6))
    b.add_theme_color_override("font_outline_color",Color(0.05,0.0,0.08))
    b.add_theme_constant_override("outline_size",5)
    var nrm=_pause_button_style("res://assets/ui/pause_btn_normal.png")
    var hov=_pause_button_style("res://assets/ui/pause_btn_hover.png")
    b.add_theme_stylebox_override("normal",nrm)
    b.add_theme_stylebox_override("hover",hov)
    b.add_theme_stylebox_override("pressed",hov)
    b.pressed.connect(action)
    parent.add_child(b)
    return b

func _pause_button_style(path:String):
    var st=StyleBoxTexture.new()
    st.texture=GA.get_asset(path)
    st.texture_margin_left=26; st.texture_margin_right=26
    st.texture_margin_top=18; st.texture_margin_bottom=18
    st.content_margin_left=10; st.content_margin_right=10
    return st

## Gothic 9-slice button frame (dark panel, steel/red border, thorn corners).
func _button_style(path:String):
    var st=StyleBoxTexture.new()
    st.texture=GA.get_asset(path)
    st.texture_margin_left=16; st.texture_margin_right=16
    st.texture_margin_top=14; st.texture_margin_bottom=14
    st.content_margin_left=10; st.content_margin_right=10
    return st

func _panel_style(fill:Color,border:Color):
    var s=StyleBoxFlat.new(); s.bg_color=fill; s.border_color=border
    s.set_border_width_all(1); s.set_corner_radius_all(2); s.content_margin_left=8; s.content_margin_right=8
    return s

const HUD_SCALE := 0.34   # on-screen size of the HUD (make smaller/bigger here); art is stored at 0.84 of the mockup
const HUD_ART_SCALE := 0.84
const HUD_FONT := "res://assets/fonts/DejaVuSerifCondensed-Bold.ttf"
const DLG_W := 548.0    # on-screen width of the dialogue frame
const DLG_Y := 128.0    # top of the dialogue frame (just under the HUD info bar)

func _hud_pos(mx:float,my:float)->Vector2:
    return Vector2((mx-20.0)*HUD_SCALE,(my-40.0)*HUD_SCALE)

func _hud_tex(path:String,pos:Vector2)->TextureRect:
    var t=TextureRect.new()
    t.texture=GA.get_asset(path)
    t.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    t.stretch_mode=TextureRect.STRETCH_SCALE
    t.mouse_filter=Control.MOUSE_FILTER_IGNORE
    t.position=pos
    if t.texture: t.size=t.texture.get_size()*(HUD_SCALE/HUD_ART_SCALE)
    return t

func _hud_label(key:String,mx:float,my:float,w:float,center:bool=false)->Label:
    var l=Label.new()
    l.position=_hud_pos(mx,my)+Vector2(0,-12)
    var k=HUD_SCALE/0.42
    l.size=Vector2(w*k,24)
    l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    if center: l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    l.mouse_filter=Control.MOUSE_FILTER_IGNORE
    var f=GA.get_asset(HUD_FONT)
    if f: l.add_theme_font_override("font",f)
    l.add_theme_font_size_override("font_size",maxi(9,int(round(14.0*k))))
    l.add_theme_color_override("font_color",Color(0.88,0.92,1.0))
    l.add_theme_color_override("font_outline_color",Color(0,0,0,0.95))
    l.add_theme_constant_override("outline_size",2)
    hud.add_child(l)
    hud_labels[key]=l
    return l

func _adopt_scene_hud(root:Control)->bool:
    var h=root.get_node_or_null("HUD") as Control
    if h==null: return false
    hud=h
    health_bar=hud.get_node("HealthBar") as ProgressBar
    hp_fill_tex=GA.get_asset("res://assets/ui/hud_hp_fill.png")
    hp_draw=health_bar.get_node("HPFill") as Control
    hp_draw.draw.connect(_draw_hp_fill)
    health_bar.value_changed.connect(func(_v): hp_draw.queue_redraw())
    health_bar.changed.connect(func(): hp_draw.queue_redraw())
    for key in ["lv","xp","coins","potions","soul","hp"]:
        hud_labels[key]=hud.get_node("Label_"+key) as Label
    return true

func _build_hud(root:Control):
    if _adopt_scene_hud(root): return     # HUD is defined in main.tscn (edit it in the editor)
    hud=Control.new()
    hud.position=Vector2(20,10)
    hud.mouse_filter=Control.MOUSE_FILTER_IGNORE
    root.add_child(hud)
    hud.add_child(_hud_tex("res://assets/ui/hud_top.png",Vector2.ZERO))
    hud.add_child(_hud_tex("res://assets/ui/hud_hp.png",_hud_pos(30,195)))
    hud.add_child(_hud_tex("res://assets/ui/hud_icon_xp.png",_hud_pos(395,100)))
    hud.add_child(_hud_tex("res://assets/ui/hud_icon_coin.png",_hud_pos(712,100)))
    hud.add_child(_hud_tex("res://assets/ui/hud_icon_potion.png",_hud_pos(1000,95)))
    hud.add_child(_hud_tex("res://assets/ui/hud_icon_soul.png",_hud_pos(1328,95)))
    health_bar=ProgressBar.new()
    # The fill sits exactly inside the dark channel of hud_hp.png (channel = x 133..714, y 27..80 in the art).
    var art_k=HUD_SCALE/HUD_ART_SCALE
    health_bar.position=_hud_pos(30,195)+Vector2(140,28)*art_k
    health_bar.size=Vector2(574,52)*art_k
    health_bar.show_percentage=false
    health_bar.max_value=100; health_bar.value=100
    health_bar.add_theme_stylebox_override("background",StyleBoxEmpty.new())
    health_bar.add_theme_stylebox_override("fill",StyleBoxEmpty.new())
    hud.add_child(health_bar)
    # The red fill is drawn by hand: the body stretches, the pointed tip keeps its shape,
    # so it looks right at every health value.
    hp_fill_tex=GA.get_asset("res://assets/ui/hud_hp_fill.png")
    hp_draw=Control.new()
    hp_draw.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    hp_draw.mouse_filter=Control.MOUSE_FILTER_IGNORE
    hp_draw.draw.connect(_draw_hp_fill)
    health_bar.add_child(hp_draw)
    health_bar.value_changed.connect(func(_v): hp_draw.queue_redraw())
    health_bar.changed.connect(func(): hp_draw.queue_redraw())
    _hud_label("lv",205,136,100)
    _hud_label("xp",470,136,120)
    _hud_label("coins",795,136,110)
    _hud_label("potions",1075,136,130)
    _hud_label("soul",1405,136,110)
    _hud_label("hp",945,262,97,true)

func _draw_hp_fill():
    if hp_fill_tex==null or health_bar==null: return
    var ratio=clampf(float(health_bar.value)/maxf(1.0,float(health_bar.max_value)),0.0,1.0)
    var sz:Vector2=hp_draw.size
    var w=sz.x*ratio
    if w<2.0: return
    var tw=float(hp_fill_tex.get_width()); var th=float(hp_fill_tex.get_height())
    var tip_src=70.0
    var tip_dst=minf(tip_src*(sz.y/th),w)
    var body_dst=w-tip_dst
    if body_dst>0.5:
        hp_draw.draw_texture_rect_region(hp_fill_tex,Rect2(0,0,body_dst,sz.y),Rect2(0,0,tw-tip_src,th))
    hp_draw.draw_texture_rect_region(hp_fill_tex,Rect2(body_dst,0,tip_dst,sz.y),Rect2(tw-tip_src*(tip_dst/(tip_src*(sz.y/th))),0,tip_src*(tip_dst/(tip_src*(sz.y/th))),th))

func _inv_label(parent,font,text_value:String,pos:Vector2,lsize:Vector2,font_size:int,color:Color,align:int)->Label:
    var l=Label.new(); l.text=text_value; l.position=pos; l.size=lsize
    l.horizontal_alignment=align; l.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    l.mouse_filter=Control.MOUSE_FILTER_IGNORE
    if font: l.add_theme_font_override("font",font)
    l.add_theme_font_size_override("font_size",font_size)
    l.add_theme_color_override("font_color",color)
    l.add_theme_color_override("font_outline_color",Color(0,0,0,0.9))
    l.add_theme_constant_override("outline_size",3)
    parent.add_child(l); return l

func _center_label(parent,text_value,pos,font_size):
    var l=Label.new(); l.text=text_value; l.position=pos
    var w=parent.size.x if parent.size.x>1.0 else 960.0
    l.size=Vector2(w,150)
    l.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    l.add_theme_font_size_override("font_size",font_size)
    l.add_theme_color_override("font_color",Color(0.88,0.89,0.95))
    parent.add_child(l); return l

func _set_floor_enabled(on:bool):
    if floor_body==null or not is_instance_valid(floor_body): return
    for c in floor_body.get_children():
        if c is CollisionShape2D: c.set_deferred("disabled",not on)

func _apply_area_ground():
    # per-map floor height: feet line + the physics floor (World/Ground top edge = GROUND_Y)
    GROUND_Y=float(AREA_GROUND_Y[clampi(area_index,0,AREA_GROUND_Y.size()-1)])
    if floor_body and is_instance_valid(floor_body):
        floor_body.position.y=GROUND_Y+30.0

func _ensure_floor():
    # fallback only: normally World/Ground already exists in main.tscn
    if floor_body and is_instance_valid(floor_body): return
    floor_body=StaticBody2D.new()
    floor_body.position=Vector2(world_width/2,GROUND_Y+30)
    var shape=CollisionShape2D.new()
    var rect=RectangleShape2D.new(); rect.size=Vector2(world_width,60); shape.shape=rect
    floor_body.add_child(shape); add_child(floor_body)

func show_title():
    _update_area_sound(true)
    if player and is_instance_valid(player): player.queue_free()
    for e in enemies:
        if is_instance_valid(e): e.queue_free()
    enemies.clear()
    _clear_area_nodes()
    game_started=false; paused=false; loading=false; booting=false
    _ending_active=false; _ending_ready=false
    _stop_ending_music(1.0)
    for c in end_panel.get_children(): c.queue_free()
    get_tree().paused=false
    if _title_tween and _title_tween.is_valid(): _title_tween.kill()
    menu_panel.modulate.a=1.0
    controls_panel.visible=false
    menu_panel.visible=true; pause_panel.visible=false; inv_panel.visible=false
    dialogue_panel.visible=false; loading_screen.hide_now(); end_panel.visible=false
    _hide_lose_screen()
    if title_background: title_background.modulate.a=1.0; title_background.visible=true
    _set_floor_enabled(false)
    if world_background: world_background.visible=false
    hud.visible=false; health_bar.visible=false; objective_label.visible=false
    message_label.visible=false
    queue_redraw()

func show_controls():
    controls_panel.visible=true

func start_new_game():
    flags={"castle_sigil":false,"throne_key":false,"ritual_record":false,"guard_quest":false,"lysa_quest":false,"miles_quest":false,"grave_king_defeated":false}
    fragments=[]; cleared_areas=[]; area_index=0
    if player and is_instance_valid(player):
        player.max_health=100; player.health=100; player.attack_power=18; player.defense=3
        player.xp=0; player.level=1; player.coins=0; player.potions=3; player.soul=100.0
    _start_game(false)

func continue_game():
    _start_game(true)

func _start_game(load_saved:bool):
    loading_screen.stop_boot_music(0.6)   # title/loading music ends when the player starts
    if ambience_player and not ambience_player.playing: ambience_player.play()
    menu_panel.visible=false; end_panel.visible=false; dialogue_panel.visible=false
    _stop_ending_music(0.0)
    _hide_lose_screen()
    game_started=true; paused=false
    get_tree().paused=false
    if not player or not is_instance_valid(player):
        player=PlayerScript.new()
        player.process_mode=Node.PROCESS_MODE_PAUSABLE
        player.position=player_start
        add_child(player)
        player.health_changed.connect(_on_health_changed)
        player.died.connect(_on_player_died)
        player.attacked.connect(_on_player_attacked)
        player.swing_started.connect(_on_player_swing_started)
        player.leveled_up.connect(_on_player_leveled_up)
        var camera=Camera2D.new()
        camera.position_smoothing_enabled=true; camera.position_smoothing_speed=5.0
        camera.limit_left=0; camera.limit_right=int(world_width); camera.limit_top=0; camera.limit_bottom=540
        player.add_child(camera)
    if load_saved: _load_data()
    player.defeated=false; player.health=player.max_health
    hud.visible=true; health_bar.visible=true; objective_label.visible=true; message_label.visible=true
    build_area()
    _show_loading(AREA_NAMES[area_index],loading_screen.new_game_time)
    if TUTORIAL_ENABLED and not load_saved and area_index==0: _start_tutorial()
    update_hud()

func _show_loading(area_name:String, duration:float=-1.0):
    loading=true
    if player and is_instance_valid(player): player.set_physics_process(false)
    loading_screen.begin(area_name,duration)   # duration <= 0 uses the scene's area_change_time

func _boot_loading():
    # Launch sequence: LOADING SCREEN first (real background loading) -> screen fades out completely
    # -> THEN the title art + menu (NEW GAME / CONTINUE / CONTROLS / QUIT) fade in.
    booting=true
    menu_panel.visible=false
    if title_background: title_background.visible=false
    loading_screen.begin_boot(_boot_asset_list())

func _boot_asset_list() -> Array:
    # everything the game would otherwise load on first use: title art, area backgrounds, all sprite sheets
    var list: Array = ["res://assets/backgrounds/title_screen.png"]
    list.append_array(BG_PATHS)
    for k in SpriteDefs.SHEETS.keys():
        list.append(str(SpriteDefs.SHEETS[k]["path"]))
    return list

func _reveal_title(fade:bool=false):
    booting=false
    if game_started: return
    if _title_tween and _title_tween.is_valid(): _title_tween.kill()
    menu_panel.visible=true
    if title_background: title_background.visible=true
    if fade:
        menu_panel.modulate.a=0.0
        if title_background: title_background.modulate.a=0.0
        _title_tween=create_tween()
        _title_tween.set_parallel(true)
        _title_tween.tween_property(menu_panel,"modulate:a",1.0,0.5)
        if title_background: _title_tween.tween_property(title_background,"modulate:a",1.0,0.5)
    else:
        menu_panel.modulate.a=1.0
        if title_background: title_background.modulate.a=1.0

func _finish_loading():
    if booting:
        _reveal_title(true)   # the loading screen is completely gone now
        return
    loading=false
    if player and is_instance_valid(player): player.set_physics_process(true)

func _clear_area_nodes():
    for n in bg_nodes:
        if is_instance_valid(n): n.queue_free()
    bg_nodes.clear()
    for n in npc_nodes:
        if is_instance_valid(n): n.queue_free()
    npc_nodes.clear()
    if platform_holder and is_instance_valid(platform_holder): platform_holder.queue_free()
    platform_holder=null

## Ambient crows flying across the top of the map. They live under platform_holder, so they are removed with the area.
func _spawn_crows():
    if platform_holder==null or not is_instance_valid(platform_holder): return
    var crows=CrowsScene.instantiate()
    platform_holder.add_child(crows)
    crows.setup(area_index,world_width)

## Ambient bats (same idea as the crows, same cleanup: they are children of platform_holder).
func _spawn_bats():
    if platform_holder==null or not is_instance_valid(platform_holder): return
    var bats=BatsScene.instantiate()
    platform_holder.add_child(bats)
    bats.setup(area_index,world_width)

# Volume of one area's music: data/game_config.json > audio > area_music_db (falls back to the AREA_SOUNDS table above).
func _area_music_db(ai:int) -> float:
    var table = GameData.value("audio","area_music_db",{})
    if table is Dictionary and table.has(str(ai)):
        return float(table[str(ai)])
    return float(AREA_SOUNDS[ai][1])

func _update_area_sound(force_stop:bool=false):
    # Each area ambience plays only in its own area and fades out everywhere else (and on the title screen).
    for ai in area_sound_players.keys():
        var ap:AudioStreamPlayer=area_sound_players[ai]
        if ap==null or ap.stream==null: continue
        if _area_sound_tweens.has(ai) and _area_sound_tweens[ai] and _area_sound_tweens[ai].is_valid():
            _area_sound_tweens[ai].kill()
        var want:bool=(int(ai)==area_index and not force_stop)
        var t:=create_tween()
        _area_sound_tweens[ai]=t
        if want:
            if not ap.playing:
                ap.volume_db=-80.0; ap.play()
            t.tween_property(ap,"volume_db",_area_music_db(int(ai)),2.0)
        elif ap.playing:
            t.tween_property(ap,"volume_db",-80.0,1.2)
            t.tween_callback(ap.stop)

func build_area():
    _take_level_snapshot()
    deaths_in_level=0
    _update_area_sound()
    _stop_tutorial()
    for e in enemies:
        if is_instance_valid(e): e.queue_free()
    for p in get_tree().get_nodes_in_group("projectiles"):
        p.queue_free()
    enemies.clear(); npcs.clear(); memory_pickups.clear()
    boss_spawned=false
    _clear_area_nodes()
    platform_holder=Node2D.new(); add_child(platform_holder)
    if title_background: title_background.visible=false
    # Wide backgrounds (>= world width, e.g. the graveyard panorama) are shown as ONE image;
    # 960px backgrounds are tiled twice (second copy mirrored, so the seam is invisible).
    var tex:Texture2D=GA.get_asset(BG_PATHS[area_index])
    var an_bg=_area_node(area_index)       # the map art can be swapped in the editor: World/Areas/AreaN/Background -> Texture
    var bg_node:Sprite2D=null
    if an_bg: bg_node=an_bg.get_node_or_null("Background") as Sprite2D
    if bg_node and bg_node.texture: tex=bg_node.texture
    var tw:float=tex.get_width()
    if world_background==null:      # fallback: node missing from the scene
        world_background=Sprite2D.new(); world_background.z_index=-20; add_child(world_background)
    world_background.texture=tex
    world_background.flip_h=false
    world_background.position=Vector2(tw/2.0,270)
    world_background.visible=true
    if tw<world_width:
        # narrow (960px) backgrounds: a second, mirrored copy fills the rest so the seam is invisible
        var bg2=Sprite2D.new()
        bg2.texture=tex; bg2.flip_h=true; bg2.z_index=-20
        bg2.position=Vector2(tw*1.5,270)
        add_child(bg2); bg_nodes.append(bg2)
    _apply_area_ground()
    _ensure_floor()
    _set_floor_enabled(true)
    _spawn_crows()
    _spawn_bats()
    # (the floating grey platforms were removed: the ground is the only walkable surface)
    exit_x=world_width-75.0
    var an=_area_node(area_index)
    var ex=an.get_node_or_null("Exit") if an else null
    if ex: exit_x=ex.position.x
    player.global_position=player_start
    player.velocity=Vector2.ZERO
    _spawn_area_enemies()
    _spawn_npcs()
    _spawn_pickups()
    queue_redraw()

# ---- data placed in scenes/main.tscn (World/Areas/<area>/...) -------------------------------------
# Each area has: Enemies/* (Marker2D, metadata "kind"), Boss, NPCs/* (metadata "display_name", "text"),
# Memories/*, Exit. Move/rename/add/delete the markers in the editor. If the scene has no markers the
# values below (BASE_ENEMY_COUNT, ENEMY_POOLS, hard-coded NPCs ...) are used as before.
func _area_node(idx:int)->Node:
    var areas=get_node_or_null("World/Areas")
    if areas==null: return null
    for c in areas.get_children():
        if int(c.get_meta("area_index",-1))==idx: return c
    return null

func _area_group(idx:int,group_name:String)->Node:
    var an=_area_node(idx)
    if an==null: return null
    var g=an.get_node_or_null(group_name)
    if g and g.get_child_count()>0: return g
    return null

func _other_enemy_markers(idx:int)->Array:
    var out:Array=[]
    var g=_area_group(idx,"Enemies")
    if g:
        for m in g.get_children():
            if str(m.get_meta("kind","Skeleton"))!="Zombie": out.append(m)
    return out

# total enemies of a stage = the zombie wave + the other enemies (skeletons, ghouls, ...) placed as markers in scenes/main.tscn
func enemy_count_for_area(idx:int)->int:
    return int(ZOMBIES_PER_STAGE[clampi(idx,0,ZOMBIES_PER_STAGE.size()-1)])+_other_enemy_markers(idx).size()

func _spawn_area_enemies():
    spawn_gen+=1
    zombie_queue=0; zombie_pending=0; zombie_spots.clear()
    if cleared_areas.has(area_index): return   # already cleared, don't respawn
    var total:int=int(ZOMBIES_PER_STAGE[clampi(area_index,0,ZOMBIES_PER_STAGE.size()-1)])
    # graves: evenly spaced along the stage
    var x_start=450.0
    var x_end=world_width-220.0
    for i in range(8): zombie_spots.append(Vector2(x_start+(x_end-x_start)*float(i)/7.0,GROUND_Y))
    # the other enemies (everything that is not a Zombie) spawn standing at their markers like before
    for m in _other_enemy_markers(area_index):
        var enemy=EnemyScript.new()
        enemy.setup(str(m.get_meta("kind","Skeleton")),player,false)
        enemy.world_width=world_width
        enemy.process_mode=Node.PROCESS_MODE_PAUSABLE
        enemy.position=Vector2(m.position.x,m.position.y-35.0)
        add_child(enemy); enemies.append(enemy)
        enemy.defeated.connect(_on_enemy_defeated.bind(enemy))
    var start_n:int=mini(int(ZOMBIES_AT_START[clampi(area_index,0,ZOMBIES_AT_START.size()-1)]),total)
    zombie_queue=total-start_n
    for i in range(start_n):
        _spawn_zombie(zombie_spots[int(floor(float(i*zombie_spots.size())/float(start_n)))])
    # The Grave King does NOT spawn with the other enemies. He is summoned by _spawn_area_boss() once the
    # last regular enemy of the Final Arena has fallen (see _on_enemy_defeated). If the arena has no regular
    # enemies at all, he appears right away.
    if BOSS_BY_AREA.has(area_index) and not cleared_areas.has(area_index) and enemies.is_empty():
        _spawn_area_boss()

func _spawn_zombie(pos:Vector2):
    var enemy=EnemyScript.new()
    enemy.setup("Zombie",player,false)
    enemy.world_width=world_width
    enemy.process_mode=Node.PROCESS_MODE_PAUSABLE
    enemy.detect_range=700.0
    enemy.position=pos
    add_child(enemy); enemies.append(enemy)
    enemy.defeated.connect(_on_enemy_defeated.bind(enemy))
    enemy.begin_rise()

func _zombies_remaining()->int:
    return zombie_queue+zombie_pending

func _enemies_left()->int:
    return enemies.size()+_zombies_remaining()

# a dead zombie opens the next grave: one that is not on top of the player and not already in use
func _schedule_next_zombie():
    if zombie_queue<=0: return
    zombie_queue-=1; zombie_pending+=1
    get_tree().create_timer(ZOMBIE_RISE_DELAY,false).timeout.connect(_rise_next_zombie.bind(spawn_gen))

func _rise_next_zombie(gen:int):
    if gen!=spawn_gen or not is_instance_valid(player) or zombie_spots.is_empty(): return
    zombie_pending=maxi(0,zombie_pending-1)
    var px:float=player.global_position.x
    var best:Vector2=zombie_spots[0]; var best_score:float=-1e9
    for sp in zombie_spots:
        var d:float=absf(sp.x-px)
        var score:float=-absf(d-420.0)+randf()*140.0
        if d<220.0: score-=1000.0
        for e in enemies:
            if is_instance_valid(e) and absf(e.global_position.x-sp.x)<90.0: score-=500.0
        if score>best_score: best_score=score; best=sp
    _spawn_zombie(best)

func _spawn_area_boss():
    if boss_spawned or not BOSS_BY_AREA.has(area_index): return
    boss_spawned=true
    var boss=EnemyScript.new(); boss.setup(str(BOSS_BY_AREA[area_index]),player,true)
    boss.world_width=world_width
    boss.process_mode=Node.PROCESS_MODE_PAUSABLE
    var an=_area_node(area_index)
    var bm=an.get_node_or_null("Boss") if an else null
    boss.position=Vector2(bm.position.x,bm.position.y-35.0) if bm else Vector2(1250,430)
    add_child(boss); enemies.append(boss)
    if area_index==5: boss.defeated.connect(_on_boss_defeated.bind(boss))          # Grave King -> Elder Marlock / Rest In Peace
    else: boss.defeated.connect(_on_castle_boss_defeated.bind(boss))               # Undead Knight -> Throne Key

func _spawn_npcs():
    if area_index==1 and not cleared_areas.has(1): return    # villagers appear after the village is cleared
    if area_index==5 and bool(flags.get("grave_king_defeated",false)):
        _spawn_final_marlock(); return                       # the Grave King is dead: Elder Marlock waits for the warrior
    var group=_area_group(area_index,"NPCs")
    if group:
        # NPCs / interactables placed in the editor (edit position and metadata "text" in the Inspector)
        for m in group.get_children():
            _add_npc(str(m.get_meta("display_name",m.name)),m.position.x,str(m.get_meta("text","")))
        return
    _spawn_npcs_default()

# Final Arena, after the Grave King has fallen: Elder Marlock stands a few steps away. The warrior has to WALK to him
# and press E to talk - that conversation is what starts the Rest In Peace ending (see _talk).
func _spawn_final_marlock():
    for n in npcs:
        if n.name=="Elder Marlock": return
    var px:float=player.global_position.x if (player and is_instance_valid(player)) else 400.0
    var mx:float=px+520.0
    if mx>world_width-140.0: mx=px-520.0
    mx=clampf(mx,140.0,world_width-140.0)
    _add_npc("Elder Marlock",mx,"Elder Marlock: Come closer, warrior. It is over.")
    var entry=npcs.back()
    if entry["node"] and is_instance_valid(entry["node"]): entry["node"].flip_h=(mx>px)    # he faces the warrior

func _spawn_npcs_default():
    if area_index==1:
        # The villagers stay hidden until every enemy in the village has been defeated.
        if not cleared_areas.has(1): return
        _add_npc("Village Guard",360,"The road is unsafe. Clear the nearby path, then return to me.")
        _add_npc("Lysa",560,"I study the curse. Find the memory shrine in the forest; it may reveal who awakened you.")
        _add_npc("Niño the Merchant",790,"Coins for supplies! Press E near me to buy a potion for 15 coins.")
        _add_npc("Elder Marlock",1020,"The old ritual tried to conquer death. Eight memories may reveal its cost.")
        _add_npc("Miles the Great",1300,"A warrior must learn when to strike and when to evade. The castle is full of elites.")
    elif area_index==0:
        _add_npc("Grave Echo",680,"You awaken among the forgotten. Find the crypt key and follow the blue flame.")
    elif area_index==2:
        _add_npc("Memory Shrine",1250,"The first memory stirs. Press E to claim the fragment.")
    elif area_index==3:
        _add_npc("Ritual Record",1350,"A record of forbidden soul magic. Press E to recover it.")
    elif area_index==4:
        _add_npc("Throne Key",1480,"The key to the Final Arena. Press E to take it.")
    # (no final-choice altar: defeating the Grave King starts the Rest In Peace ending directly)

func _add_npc(npc_name:String,x:float,text_value:String):
    var entry={"name":npc_name,"x":x,"text":text_value,"used":false,"node":null,"talk_t":0.0}
    if NPC_SHEETS.has(npc_name):
        var node=AnimSprite.new()
        add_child(node)
        node.process_mode=Node.PROCESS_MODE_PAUSABLE
        node.setup(NPC_SHEETS[npc_name],AnimSprite.CHAR_SCALE)
        node.position=Vector2(x,GROUND_Y)
        node.z_index=1
        node.play("idle")
        entry["node"]=node
        npc_nodes.append(node)
    else:
        # glowing interactable: pedestal + crystal + violet flame (scenes/props/echo_object.tscn)
        var prop=EchoObjectScene.instantiate()
        prop.position=Vector2(x,GROUND_Y)
        add_child(prop)
        npc_nodes.append(prop)
    # ornate name plate (+ [E] prompt) above the character / object (scenes/props/name_plate.tscn)
    var plate=NamePlateScene.instantiate()
    plate.title=npc_name
    plate.position=Vector2(x,GROUND_Y-130.0 if entry["node"]!=null else GROUND_Y-122.0)
    add_child(plate)
    npc_nodes.append(plate)
    entry["plate"]=plate
    npcs.append(entry)

func _spawn_pickups():
    var group=_area_group(area_index,"Memories")
    if group:
        for m in group.get_children():
            _add_memory_pickup(float(m.position.x))
        return
    var places={0:[550,1050],1:[1480],2:[820,1250],3:[600,1100],4:[750],5:[]}
    for x in places[area_index]:
        _add_memory_pickup(float(x))

# a memory fragment = the animated blue flame scene (scenes/props/memory_flame.tscn) standing 6 px above the ground line
func _add_memory_pickup(x:float):
    var flame=MemoryFlameScene.instantiate()
    flame.position=Vector2(x,GROUND_Y)
    add_child(flame)
    npc_nodes.append(flame)
    memory_pickups.append({"x":x,"collected":false,"node":flame})

func _process(delta):
    if not game_started: return
    queue_redraw()
    # the player's overhead HP bar would sit right on top of the [E] prompt / name label -> hide it while one is showing
    if player and is_instance_valid(player):
        var near_any:=false
        var ppx:float=player.global_position.x
        for n in npcs:
            if absf(ppx-float(n.x))<75.0: near_any=true
        for m in memory_pickups:
            if not m.collected and absf(ppx-float(m.x))<58.0: near_any=true
        player.bar_hidden=near_any and not dialogue_panel.visible
        _update_world_prompts(ppx)
    # keep the pickup / status banner clear of the dialogue frame
    message_label.position.y=(DLG_Y+309.0*(DLG_W/926.0)+8.0) if (dialogue_panel.visible or _tutorial_panel_up()) else 242.0
    if message_time>0:
        message_time-=delta
        if message_time<=0:
            message_label.text=""; message_label2.text=""; message_frame.visible=false
    # the CONTROLS page (opened from the pause menu) closes with E / Esc before anything else reacts
    if controls_panel.visible:
        if Input.is_action_just_pressed("pause") or Input.is_action_just_pressed("interact"): controls_panel.visible=false
        return
    if _ending_active:               # Elder Marlock's farewell: E advances (clicking the box works too)
        if Input.is_action_just_pressed("interact"): _advance_ending_dialogue()
        return
    if end_panel.visible: return    # ending screen is up: only its MAIN MENU button is active
    # keys that must also work while the game is paused
    if Input.is_action_just_pressed("pause") and not loading:
        if dialogue_panel.visible and not player.defeated: dialogue_panel.visible=false
        elif inv_panel.visible: toggle_inventory()
        else: toggle_pause()
    if Input.is_action_just_pressed("inventory") and not loading and not pause_panel.visible:
        toggle_inventory()
    if Input.is_action_just_pressed("interact") and dialogue_panel.visible and not player.defeated:
        dialogue_panel.visible=false
        return
    if paused or loading: return
    if Input.is_action_just_pressed("interact"):
        if player.defeated: _on_player_respawn()
        else: _interact()
    if Input.is_action_just_pressed("potion"):
        if player.potions>0 and player.health<player.max_health:
            player.potions-=1; player.heal(35); _message("You drink a healing potion.")
        else: _message("No potion needed or none left.")
    if Input.is_action_just_pressed("map"):
        _message("JOURNAL: "+AREA_NAMES[area_index]+"  |  Memories "+str(fragments.size())+"/8")
    if Input.is_action_just_pressed("soul_slash"):
        _soul_slash()
    if Input.is_action_just_pressed("spectral_guard"):
        if player.soul>=25:
            player.soul-=25; player.invulnerable=max(player.invulnerable,1.4); _message("SPECTRAL GUARD!")
        else: _message("Not enough Soul Meter.")
    for n in npcs:
        var node=n["node"]
        if node and is_instance_valid(node):
            node.flip_h = player.global_position.x < n["x"]
            if n["talk_t"]>0.0:
                n["talk_t"]-=delta
                if n["talk_t"]<=0.0: node.play("idle")
    if player and is_instance_valid(player):
        player.global_position.x=clamp(player.global_position.x,20,world_width-20)
        if player.global_position.x>exit_x:
            _next_area()
        elif player.global_position.x<30 and area_index>0:
            _previous_area()
    update_hud()

# [E] prompt plates over NPCs / objects and the [E] label over memory flames (nodes live in scenes/props/)
func _update_world_prompts(px:float):
    var talking=dialogue_panel.visible
    for n in npcs:
        var plate=n.get("plate")
        if plate and is_instance_valid(plate): plate.show_prompt=absf(px-float(n.x))<75.0 and not talking
    for m in memory_pickups:
        var f=m.get("node")
        if f and is_instance_valid(f):
            var e=f.get_node_or_null("EPrompt")
            if e: e.visible=absf(px-float(m.x))<58.0

func _interact():
    var px=player.global_position.x
    for item in memory_pickups:
        if not item.collected and abs(px-item.x)<58:
            item.collected=true
            if item.node and is_instance_valid(item.node): item.node.queue_free()
            if fragments.size()<8: fragments.append(area_index*100+int(item.x))
            player.memory_fragments=fragments.size(); player.gain_xp(30)
            _play_sfx("item_pickup.wav")
            save_game(true)
            _message("Memory Fragment recovered. ("+str(fragments.size())+"/8)")
            return
    for n in npcs:
        if abs(px-n.x)<75:
            _talk(n); return
    if area_index==0 and px>600:
        flags["guard_quest"]=true; _message("You found the crypt key. The village road is open.")
        return
    _message("Nothing to interact with here.")

# Final scene lines come from data/final_dialogue.json: an Array of {"speaker","text"} (any number of lines, any speaker).
# If that file is missing/empty, falls back to the old ending_1..ending_4 keys of game_config.json, then the built-in lines.
func _ending_from_config() -> Array:
    var out: Array = []
    var lines = GameData.final_dialogue().get("lines", [])
    if lines is Array:
        for l in lines:
            if l is Dictionary and str(l.get("text","")).strip_edges()!="":
                out.append({"speaker":str(l.get("speaker","")),"text":str(l["text"])})
            elif l is String and l.strip_edges()!="":
                out.append({"speaker":"","text":l})
    if not out.is_empty(): return out
    for i in range(DEFAULT_ENDING_LINES.size()):
        out.append({"speaker":"","text":GameData.text("ending_%d" % (i + 1), DEFAULT_ENDING_LINES[i])})
    return out

func _ending_line_text(ln:Dictionary) -> String:
    var sp:String=str(ln.get("speaker",""))
    return (sp+": "+str(ln["text"])) if sp!="" else str(ln["text"])

# Elder Marlock animates (mouth moves) only while HE is the speaker; the warrior has no talk animation and just stands.
func _ending_line_is_marlock(ln:Dictionary) -> bool:
    var sp:String=str(ln.get("speaker","")).to_lower()
    if sp=="": sp=str(ln["text"]).to_lower().get_slice(":",0)     # old style lines that start with "Elder Marlock: ..."
    return sp.contains("marlock")

func _talk(n:Dictionary):
    var who:String=n.name
    if who=="Elder Marlock" and area_index==5 and bool(flags.get("grave_king_defeated",false)):
        var mnode=n["node"]
        if mnode and is_instance_valid(mnode): mnode.play("talk",true)
        _finish_ending()          # talking to Elder Marlock after the Grave King = claim your rest -> Rest In Peace ending
        return
    var line:String=n.text
    if who=="Village Guard":
        flags["guard_quest"]=true
        if not n["used"]:
            n["used"]=true
            player.coins+=20
            _play_sfx("coin_drop.mp3")
            line=GameData.text("guard_first","Guard: The path is clearer now. Take this 20 coins. The village needs brave souls.")
        else:
            line=GameData.text("guard_again","Guard: Stay safe out there. The forest is worse than the graveyard.")
    elif who=="Lysa":
        flags["lysa_quest"]=true
        line=GameData.text("lysa","Lysa: Find memory fragments. Six or more can restore the truth and let you rest in peace.")
    elif who=="Niño the Merchant":
        if player.coins>=15:
            player.coins-=15; player.potions+=1
            _play_sfx("item_pickup.wav")
            line=GameData.text("nino_buy","Niño: A wise purchase. One healing potion added to your pack.")
        else:
            line=GameData.text("nino_poor","Niño: Potions cost 15 coins. Earn coins by defeating enemies and completing quests.")
    elif who=="Elder Marlock":
        line=GameData.text("marlock","Elder Marlock: The Cave holds the Castle Sigil. The Cursed Castle holds the Throne Key.")
    elif who=="Miles the Great":
        flags["miles_quest"]=true
        line=GameData.text("miles","Miles: Heavy attacks hit hard but leave you open. Watch the enemy's wind-up, then dodge.")
    elif who=="Ritual Record":
        flags["ritual_record"]=true; flags["castle_sigil"]=true
        line=GameData.text("ritual_record","You recover the ritual record and the Castle Sigil. The Cursed Castle route is open.")
    elif who=="Throne Key":
        flags["throne_key"]=true
        line=GameData.text("throne_key","You take the Throne Key. It opens the Final Arena.")
    var node=n["node"]
    if node and is_instance_valid(node):
        node.play("talk",true)
        n["talk_t"]=2.4
    dialogue_label.text=line+"\n\n[ E / click ] Continue"
    dialogue_panel.visible=true
    save_game(true)

func _unhandled_key_input(event):
    if not (event is InputEventKey) or not event.pressed or event.echo: return
    # Title screen: the CONTROLS page can be closed with the keyboard too
    if not game_started and controls_panel.visible:
        if event.keycode in [KEY_E,KEY_ENTER,KEY_KP_ENTER,KEY_ESCAPE,KEY_SPACE]:
            controls_panel.visible=false

func _soul_slash():
    if player.soul<35: _message("Not enough Soul Meter."); return
    player.soul-=35
    var fx=SlashFx.new()
    fx.facing=player.facing
    fx.position=player.global_position
    fx.z_index=5
    fx.process_mode=Node.PROCESS_MODE_PAUSABLE
    add_child(fx)
    for e in enemies:
        if is_instance_valid(e) and not e.is_dead and not e.rising and abs(e.global_position.x-player.global_position.x)<260 and sign(e.global_position.x-player.global_position.x)==player.facing:
            e.take_hit(player.attack_power+22,player.global_position.x)
    _play_sfx("soul_slash.mp3")
    _message("SOUL SLASH!")

func _on_player_swing_started(heavy:bool):
    _play_sfx("player_heavy_attack.mp3" if heavy else "sword_swing.mp3")

func _on_player_attacked(pos:Vector2,facing:int,heavy:bool):
    var reach=125 if heavy else 100
    var damage=player.attack_power*(2 if heavy else 1)
    var hit_any=false
    for e in enemies:
        if is_instance_valid(e) and not e.is_dead and not e.rising:
            var dx=e.global_position.x-pos.x
            if abs(dx)<reach and (sign(dx)==facing or abs(dx)<20) and abs(e.global_position.y-pos.y)<95:
                e.take_hit(damage,pos.x)
                hit_any=true
    if hit_any:
        _play_sfx("sword_hit.wav")
        player.soul=min(100.0,player.soul+(10 if heavy else 5))

func _on_enemy_defeated(reward_xp:int,reward_coins:int,enemy:Node):
    _play_sfx("enemy_defeat.wav")
    if is_instance_valid(player):
        player.gain_xp(reward_xp); player.coins+=reward_coins
        _message("Enemy defeated  +"+str(reward_xp)+" XP  +"+str(reward_coins)+" coins")
    if enemy in enemies: enemies.erase(enemy)
    _schedule_next_zombie()
    if enemies.is_empty() and _zombies_remaining()==0 and BOSS_BY_AREA.has(area_index) and not boss_spawned and not cleared_areas.has(area_index):
        # every minion is dead -> the stage boss awakens (the stage is NOT cleared yet)
        _spawn_area_boss()
        _message("ALL ENEMIES DEFEATED. THE "+str(BOSS_BY_AREA[area_index]).to_upper()+" AWAKENS!")
        return
    if enemies.is_empty() and _zombies_remaining()==0:
        if not cleared_areas.has(area_index): cleared_areas.append(area_index)
        if area_index==0: flags["guard_quest"]=true
        if area_index==1 and npcs.is_empty():
            _spawn_npcs()
            queue_redraw()
        if area_index<5: _message("STAGE CLEAR! The way forward is open.  Next stage: "+str(enemy_count_for_area(area_index+1))+" enemies.")
        save_game(true)
    if area_index==4 and enemies.is_empty() and _zombies_remaining()==0:
        flags["throne_key"]=true
        _message("Castle elites defeated. The Throne Key is revealed.")

func _on_boss_defeated(reward_xp:int,reward_coins:int,boss:Node):
    player.gain_xp(reward_xp); player.coins+=reward_coins
    if boss in enemies: enemies.erase(boss)
    # The curse is broken, but the ending does NOT start by itself: Elder Marlock appears in the arena and the
    # warrior must walk to him and press E to claim his rest (see _spawn_final_marlock / _talk).
    flags["grave_king_defeated"]=true
    if not cleared_areas.has(5): cleared_areas.append(5)
    if player and is_instance_valid(player): player.invulnerable=999.0     # nothing can hurt him now
    _spawn_final_marlock()
    queue_redraw()
    _message("THE GRAVE KING HAS FALLEN. Walk to Elder Marlock and press E to claim your rest.")
    save_game(true)

# Cursed Castle boss: the Undead Knight. Beating him clears the stage and reveals the Throne Key.
func _on_castle_boss_defeated(reward_xp:int,reward_coins:int,boss:Node):
    _play_sfx("enemy_defeat.wav")
    if player and is_instance_valid(player):
        player.gain_xp(reward_xp); player.coins+=reward_coins
    if boss in enemies: enemies.erase(boss)
    if not cleared_areas.has(area_index): cleared_areas.append(area_index)
    flags["throne_key"]=true
    _message("THE UNDEAD KNIGHT HAS FALLEN. The Throne Key is revealed.  STAGE CLEAR!")
    save_game(true)

func _on_player_leveled_up(new_level:int):
    _message("LEVEL UP!  You are now level "+str(new_level)+".")

func _on_health_changed(value:int,maximum:int):
    health_bar.max_value=maximum; health_bar.value=value
    health_bar.modulate=Color(1,0.5,0.5) if value<maximum*0.25 else Color(1,1,1)

func _on_player_died():
    if true:
        var death_stream=GA.get_asset("res://assets/audio/player_death.mp3")
        if death_stream:
            if _death_player==null or not is_instance_valid(_death_player):
                _death_player=AudioStreamPlayer.new()
                add_child(_death_player)
            _death_player.stream=death_stream; _death_player.volume_db=0; _death_player.play()
    if true:
        var voice_stream=GA.get_asset("res://assets/audio/player_death_voice.mp3")
        if voice_stream:
            if _death_voice_player==null or not is_instance_valid(_death_voice_player):
                _death_voice_player=AudioStreamPlayer.new()
                add_child(_death_voice_player)
            _death_voice_player.stream=voice_stream; _death_voice_player.volume_db=0; _death_voice_player.play()
    dialogue_panel.visible=false
    deaths_in_level+=1
    var deaths_left:int=MAX_DEATHS_PER_LEVEL-deaths_in_level
    if deaths_left<=0:
        if lose_hint: lose_hint.text="Death "+str(deaths_in_level)+"/"+str(MAX_DEATHS_PER_LEVEL)+"  -  Press  E  to restart the level"
        _message("Defeated "+str(MAX_DEATHS_PER_LEVEL)+" times. The level will reset.")
    else:
        if lose_hint: lose_hint.text="Death "+str(deaths_in_level)+"/"+str(MAX_DEATHS_PER_LEVEL)+"  -  Press  E  to respawn at the checkpoint"+("\nOne more death resets the level!" if deaths_left==1 else "")
        _message("Defeated. ("+str(deaths_in_level)+"/"+str(MAX_DEATHS_PER_LEVEL)+" deaths)")
    _show_lose_screen()

# A stage counts as finished once all of its enemies are defeated (the Final Arena also needs the Grave King dead).
# Both leaving to the NEXT stage and going back to the PREVIOUS stage require this.
func _stage_finished()->bool:
    if enemies.size()>0 or _zombies_remaining()>0: return false
    if cleared_areas.has(area_index): return true
    return not BOSS_BY_AREA.has(area_index)     # boss stages are only finished once their boss is dead

func _next_area():
    if not _stage_finished():
        _message("Defeat all enemies first ("+str(_enemies_left())+" left)."); player.global_position.x=world_width-130; return
    if area_index==3 and not flags["castle_sigil"]:
        _message("Find the Ritual Record and Castle Sigil first."); player.global_position.x=world_width-130; return
    if area_index==4 and not flags["throne_key"]:
        _message("Find the Throne Key first."); player.global_position.x=world_width-130; return
    if area_index==5: return
    area_index+=1
    dialogue_panel.visible=false
    _show_loading(AREA_NAMES[area_index])
    build_area()
    save_game(true); _message("Entered "+AREA_NAMES[area_index])

func _previous_area():
    if not _stage_finished():
        _message("Finish this stage first. You cannot go back until every enemy is defeated ("+str(_enemies_left())+" left)."); player.global_position.x=80; return
    area_index-=1
    dialogue_panel.visible=false
    _show_loading(AREA_NAMES[area_index])
    build_area(); player.global_position.x=world_width-100
    _message("Returned to "+AREA_NAMES[area_index])

func _finish_ending():
    if end_panel.visible: return          # ending already showing -> never run it twice
    dialogue_panel.visible=false
    if player and is_instance_valid(player):      # the hero stands still while the ending plays
        player.velocity=Vector2.ZERO
        player.set_physics_process(false)
    for child in end_panel.get_children(): child.queue_free()    # nothing left over from an earlier ending
    _start_peace_cutscene()           # ending map + Elder Marlock's farewell, then the Rest In Peace card

# ---- Rest In Peace ending: the new ending map, Elder Marlock tells the warrior he can rest ----------
func _start_peace_cutscene():
    _play_ending_music()
    _ending_active=true; _ending_ready=false; _ending_idx=0
    _ending_lines=ENDING_LINES.duplicate()
    hud.visible=false; health_bar.visible=false; objective_label.visible=false
    end_panel.visible=true
    end_panel.color=Color(0,0,0,1)
    # The ending map is editable in scenes/main.tscn -> World/Areas/Area6 (Background texture, Hero + Marlock markers)
    var an6=_area_node(6)
    var bg_tex:Texture2D=GA.get_asset(ENDING_BG)
    var hero_pos:=Vector2(360,ENDING_FLOOR_Y)
    var marlock_pos:=Vector2(600,ENDING_FLOOR_Y)
    var hero_mul:=1.7
    var marlock_mul:=1.7
    if an6:
        var abg=an6.get_node_or_null("Background") as Sprite2D
        if abg and abg.texture: bg_tex=abg.texture
        var hm=an6.get_node_or_null("Hero") as Node2D
        if hm:
            hero_pos=hm.position
            var hp=hm.get_node_or_null("Preview") as Node2D
            if hp: hero_mul=absf(hp.scale.x)
        var mm=an6.get_node_or_null("Marlock") as Node2D
        if mm:
            marlock_pos=mm.position
            var mp=mm.get_node_or_null("Preview") as Node2D
            if mp: marlock_mul=absf(mp.scale.x)
    var bg:=TextureRect.new()
    bg.texture=bg_tex
    bg.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    bg.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_COVERED     # fills the 960x540 screen, centred on the castle
    bg.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
    bg.position=Vector2.ZERO; bg.size=Vector2(960,540)
    bg.mouse_filter=Control.MOUSE_FILTER_IGNORE
    bg.set_meta("ending_keep",true)
    end_panel.add_child(bg)
    # the warrior (left, faces right) and Elder Marlock (right, faces left) stand on the plaza
    var hero=AnimSprite.new()
    end_panel.add_child(hero)
    hero.setup("undead_warrior",AnimSprite.CHAR_SCALE)
    hero.scale*=hero_mul
    hero.position=hero_pos
    hero.play("idle",true)
    hero.set_meta("ending_keep",true)
    _ending_marlock=AnimSprite.new()
    end_panel.add_child(_ending_marlock)
    _ending_marlock.setup("elder_marlock",AnimSprite.CHAR_SCALE)
    _ending_marlock.scale*=marlock_mul
    _ending_marlock.flip_h=true
    _ending_marlock.position=marlock_pos
    _ending_marlock.play("idle",true)
    _ending_marlock.set_meta("ending_keep",true)
    for n in [bg,hero,_ending_marlock]: n.modulate.a=0.0
    var t:=create_tween()
    t.tween_property(bg,"modulate:a",1.0,1.4)
    t.parallel().tween_property(hero,"modulate:a",1.0,1.4)
    t.parallel().tween_property(_ending_marlock,"modulate:a",1.0,1.4)
    t.tween_callback(func():
        _ending_ready=true
        _ending_show_line())

# peaceful ending music: the arena ambience fades out, the peaceful track fades in and loops until the player leaves the ending
func _play_ending_music():
    var stream=GA.get_asset(ENDING_MUSIC)
    if stream==null: return
    if "loop" in stream: stream.loop=true
    _update_area_sound(true)                          # fade out the Final Arena ambience
    if ambience_player and ambience_player.playing: ambience_player.stop()
    if _ending_music_player==null or not is_instance_valid(_ending_music_player):
        _ending_music_player=AudioStreamPlayer.new()
        add_child(_ending_music_player)
    if _ending_music_tween and _ending_music_tween.is_valid(): _ending_music_tween.kill()
    _ending_music_player.stream=stream
    _ending_music_player.volume_db=-60.0
    _ending_music_player.play()
    _ending_music_tween=create_tween()
    _ending_music_tween.tween_property(_ending_music_player,"volume_db",ENDING_MUSIC_DB,2.5)

func _stop_ending_music(fade:float=1.0):
    if _ending_music_player==null or not is_instance_valid(_ending_music_player) or not _ending_music_player.playing: return
    if _ending_music_tween and _ending_music_tween.is_valid(): _ending_music_tween.kill()
    if fade<=0.0:
        _ending_music_player.stop(); return
    _ending_music_tween=create_tween()
    _ending_music_tween.tween_property(_ending_music_player,"volume_db",-60.0,fade)
    _ending_music_tween.tween_callback(_ending_music_player.stop)

func _ending_show_line():
    var ln:Dictionary=_ending_lines[_ending_idx]
    dialogue_label.text=_ending_line_text(ln)+"\n\n[ E / click ] Continue"
    dialogue_panel.visible=true
    if _ending_marlock and is_instance_valid(_ending_marlock): _ending_marlock.play("talk" if _ending_line_is_marlock(ln) else "idle",true)

func _advance_ending_dialogue():
    if not _ending_ready: return
    _ending_idx+=1
    if _ending_idx<_ending_lines.size():
        _ending_show_line()
        return
    _ending_active=false; _ending_ready=false
    dialogue_panel.visible=false
    if _ending_marlock and is_instance_valid(_ending_marlock): _ending_marlock.play("idle",true)
    _show_ending_card()

# red ornate MAIN MENU button from the ending mockup (assets/ui/ending_button.png); brighter on hover, darker when pressed
func _add_ending_menu_button(pos:Vector2,btn_size:Vector2):
    var b:=Button.new(); b.text="MAIN MENU"; b.position=pos; b.size=btn_size
    b.focus_mode=Control.FOCUS_NONE
    var tex=GA.get_asset("res://assets/ui/ending_button.png")
    for st in ["normal","hover","pressed"]:
        var sb:=StyleBoxTexture.new()
        sb.texture=tex
        sb.modulate_color=Color(1.3,1.12,1.12) if st=="hover" else (Color(0.75,0.65,0.65) if st=="pressed" else Color(1,1,1))
        b.add_theme_stylebox_override(st,sb)
    var efont=GA.get_asset(HUD_FONT)
    if efont: b.add_theme_font_override("font",efont)
    b.add_theme_font_size_override("font_size",18)
    for c in ["font_color","font_hover_color","font_pressed_color"]:
        b.add_theme_color_override(c,Color(1.0,0.9,0.74))
    b.add_theme_color_override("font_outline_color",Color(0.25,0.03,0.03,1))
    b.add_theme_constant_override("outline_size",4)
    b.pressed.connect(show_title)
    end_panel.add_child(b)
    return b

func _show_ending_card():
    end_panel.visible=true
    var keep_scene:=false
    for child in end_panel.get_children():
        if child.has_meta("ending_keep"): keep_scene=true      # the ending map + characters stay behind the card
        else: child.queue_free()
    if keep_scene:
        var dim=ColorRect.new()
        dim.color=Color(0.0,0.0,0.04,0.5)
        dim.position=Vector2.ZERO; dim.size=Vector2(960,540)
        dim.mouse_filter=Control.MOUSE_FILTER_IGNORE
        end_panel.add_child(dim)
    else:
        end_panel.color=Color(0.01,0.015,0.04,0.62)   # lighter dim so the arena shows through, like the mockup
    var title_text=""
    var body=""
    # Defeating the Grave King ALWAYS lets the warrior rest in peace.
    # Collecting 6+ of the 8 memories only changes the wording (the full truth is remembered).
    title_text=GameData.final_text("card_title","Rest In Peace")                    # data/final_dialogue.json
    if fragments.size()>=6:
        body=GameData.final_text("card_text_all_memories","You break the resurrection ritual. The trapped souls are freed, the curse fades, the truth is remembered, and at last you rest.")
    else:
        body=GameData.final_text("card_text_some_memories","You break the resurrection ritual. Some memories stay lost, but the trapped souls are freed, the curse fades, and at last you rest.")
    # Ending card (matches the mockup): skull-and-cross frame at the TOP of the screen, gold title, red divider
    # (part of the art), description, and the red MAIN MENU button right under the frame.
    # Art: assets/ui/ending_frame.png (1624x607, no text) and assets/ui/ending_button.png (688x203, no text).
    var fw:=640.0
    var fk:=fw/1624.0
    var fh:=607.0*fk
    var fx:=(960.0-fw)*0.5
    var fy:=10.0                        # high on the screen so it never covers the characters standing below
    var frame=TextureRect.new()
    frame.texture=GA.get_asset("res://assets/ui/ending_frame.png")
    frame.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    frame.stretch_mode=TextureRect.STRETCH_SCALE
    frame.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
    frame.position=Vector2(fx,fy); frame.size=Vector2(fw,fh)
    frame.mouse_filter=Control.MOUSE_FILTER_IGNORE
    end_panel.add_child(frame)
    var efont=GA.get_asset(HUD_FONT)
    var title=Label.new()
    title.text=title_text
    title.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    title.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    title.autowrap_mode=TextServer.AUTOWRAP_OFF
    title.mouse_filter=Control.MOUSE_FILTER_IGNORE
    title.position=Vector2(fx+176.0*fk,fy+(269.0-34.0)*fk); title.size=Vector2((1446.0-176.0)*fk,68.0*fk)
    if efont: title.add_theme_font_override("font",efont)
    title.add_theme_font_size_override("font_size",38)
    title.add_theme_color_override("font_color",Color(1.0,0.87,0.68))          # warm gold like the mockup
    title.add_theme_color_override("font_outline_color",Color(0.28,0.06,0.02,1))
    title.add_theme_constant_override("outline_size",6)
    end_panel.add_child(title)
    var desc=Label.new()
    desc.text=body
    desc.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    desc.vertical_alignment=VERTICAL_ALIGNMENT_CENTER
    desc.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART   # set BEFORE the size so the label actually wraps
    desc.mouse_filter=Control.MOUSE_FILTER_IGNORE
    desc.position=Vector2(fx+250.0*fk,fy+395.0*fk); desc.size=Vector2((1372.0-250.0)*fk,102.0*fk)
    desc.custom_minimum_size=Vector2(desc.size.x,0)
    if efont: desc.add_theme_font_override("font",efont)
    desc.add_theme_font_size_override("font_size",15)
    desc.add_theme_constant_override("line_spacing",4)
    desc.add_theme_color_override("font_color",Color(0.96,0.94,0.9))
    desc.add_theme_color_override("font_outline_color",Color(0.02,0.0,0.06,0.95))
    desc.add_theme_constant_override("outline_size",3)
    end_panel.add_child(desc)
    _add_ending_menu_button(Vector2((960.0-200.0)*0.5,fy+fh+2.0),Vector2(200,59))
    save_game(true)

# ---------------------------------------------------------------------------------------------
# "YOU LOSE" screen: dark red vignette fades in, the logo slams in from large, shakes, then keeps
# a slow blood-red glow pulse + floating motion until the player presses E to respawn.
# ---------------------------------------------------------------------------------------------
const LOSE_LOGO_W := 700.0

var _lose_base:=Vector2((960.0-LOSE_LOGO_W)/2.0,150.0)   # resting position of the logo (taken from the scene node when there is one)

# connects every Button that has metadata "action" (a function name of this script) to that function
func _wire_buttons(node:Node):
    for c in node.get_children():
        if c is Button and c.has_meta("action") and has_method(str(c.get_meta("action"))):
            c.pressed.connect(Callable(self,str(c.get_meta("action"))))
        _wire_buttons(c)

func _build_lose_panel(root:Control):
    lose_panel=root.get_node_or_null("LosePanel") as ColorRect     # UI/Root/LosePanel (Logo + Hint) in main.tscn
    if lose_panel:
        lose_logo=lose_panel.get_node("Logo") as TextureRect
        lose_hint=lose_panel.get_node("Hint") as Label
        lose_logo.pivot_offset=lose_logo.size/2.0
        _lose_base=lose_logo.position
        lose_panel.visible=false
        return
    lose_panel=ColorRect.new()
    root.add_child(lose_panel)
    lose_panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    lose_panel.color=Color(0.12,0.0,0.02,0.0)
    lose_panel.mouse_filter=Control.MOUSE_FILTER_IGNORE
    lose_panel.visible=false
    lose_logo=TextureRect.new()
    lose_logo.texture=GA.get_asset("res://assets/ui/you_lose.png")
    lose_logo.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    lose_logo.stretch_mode=TextureRect.STRETCH_SCALE
    lose_logo.texture_filter=CanvasItem.TEXTURE_FILTER_LINEAR
    lose_logo.mouse_filter=Control.MOUSE_FILTER_IGNORE
    var lh:=LOSE_LOGO_W*724.0/2172.0
    lose_logo.size=Vector2(LOSE_LOGO_W,lh)
    lose_logo.position=Vector2((960.0-LOSE_LOGO_W)/2.0,150.0)
    lose_logo.pivot_offset=lose_logo.size/2.0
    lose_panel.add_child(lose_logo)
    lose_hint=Label.new()
    lose_hint.text="Press  E  to respawn at the checkpoint"
    lose_hint.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    lose_hint.position=Vector2(0,150.0+lh+22.0); lose_hint.size=Vector2(960,28)
    lose_hint.mouse_filter=Control.MOUSE_FILTER_IGNORE
    var f=GA.get_asset(HUD_FONT)
    if f: lose_hint.add_theme_font_override("font",f)
    lose_hint.add_theme_font_size_override("font_size",16)
    lose_hint.add_theme_color_override("font_color",Color(0.86,0.87,0.98))
    lose_hint.add_theme_color_override("font_outline_color",Color(0.35,0.0,0.05,1))
    lose_hint.add_theme_constant_override("outline_size",4)
    lose_hint.modulate.a=0.0
    lose_panel.add_child(lose_hint)

func _show_lose_screen():
    if lose_panel==null: return
    if _lose_tween and _lose_tween.is_valid(): _lose_tween.kill()
    lose_panel.visible=true
    lose_panel.modulate.a=1.0
    lose_panel.color.a=0.0
    var base:=_lose_base
    lose_logo.position=base
    lose_logo.scale=Vector2(1.9,1.9); lose_logo.modulate=Color(1,1,1,0)
    lose_logo.rotation=deg_to_rad(-3.0)
    lose_hint.modulate.a=0.0
    var t:=create_tween()
    _lose_tween=t
    t.set_trans(Tween.TRANS_QUAD)
    # 1) screen darkens to blood red while the logo slams in from big -> normal
    t.tween_property(lose_panel,"color:a",0.62,0.55)
    t.parallel().tween_property(lose_logo,"modulate:a",1.0,0.35)
    t.parallel().tween_property(lose_logo,"scale",Vector2(1,1),0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
    t.parallel().tween_property(lose_logo,"rotation",0.0,0.45)
    # 2) impact shake
    for i in range(6):
        var amp:=10.0*(1.0-float(i)/6.0)
        t.tween_property(lose_logo,"position",base+Vector2(randf_range(-amp,amp),randf_range(-amp,amp)),0.04)
    t.tween_property(lose_logo,"position",base,0.05)
    # 3) hint fades in, then the idle loop starts
    t.tween_property(lose_hint,"modulate:a",1.0,0.5)
    t.tween_callback(_lose_idle_loop)

func _lose_idle_loop():
    if lose_panel==null or not lose_panel.visible: return
    if _lose_tween and _lose_tween.is_valid(): _lose_tween.kill()
    var base:=_lose_base
    var t:=create_tween()
    _lose_tween=t
    t.set_loops()
    t.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
    # slow glow pulse + gentle float + breathing hint text
    t.tween_property(lose_logo,"modulate",Color(1.35,0.75,0.75,1),1.1)
    t.parallel().tween_property(lose_logo,"position",base+Vector2(0,-6),1.1)
    t.parallel().tween_property(lose_logo,"scale",Vector2(1.025,1.025),1.1)
    t.parallel().tween_property(lose_hint,"modulate:a",0.45,1.1)
    t.tween_property(lose_logo,"modulate",Color(1,1,1,1),1.1)
    t.parallel().tween_property(lose_logo,"position",base+Vector2(0,4),1.1)
    t.parallel().tween_property(lose_logo,"scale",Vector2(1,1),1.1)
    t.parallel().tween_property(lose_hint,"modulate:a",1.0,1.1)

func _hide_lose_screen():
    if _lose_tween and _lose_tween.is_valid(): _lose_tween.kill()
    if lose_panel==null: return
    if not lose_panel.visible: return
    # quick fade out instead of a hard cut
    var t:=create_tween()
    _lose_tween=t
    t.tween_property(lose_panel,"modulate:a",0.0,0.25)
    t.tween_callback(func():
        lose_panel.visible=false
        lose_panel.modulate.a=1.0)

func _take_level_snapshot():
    var snap:={"fragments":fragments.duplicate(),"cleared":cleared_areas.duplicate(),"flags":flags.duplicate()}
    if player and is_instance_valid(player):
        snap["stats"]={"max_health":player.max_health,"attack":player.attack_power,"defense":player.defense,"xp":player.xp,"level":player.level,"coins":player.coins,"potions":player.potions,"soul":player.soul}
    _level_snapshot=snap

# 3rd death in a level: put the level back exactly as it was when the player entered it
# (enemies respawn, memory fragments / keys / quests collected in it are undone, player returns to the start)
func _reset_level():
    var snap:Dictionary=_level_snapshot
    if not snap.is_empty():
        fragments=snap["fragments"].duplicate()
        cleared_areas=snap["cleared"].duplicate()
        flags=snap["flags"].duplicate()
        if RESET_PLAYER_STATS_ON_LEVEL_RESET and snap.has("stats"):
            var st:Dictionary=snap["stats"]
            player.max_health=st["max_health"]; player.attack_power=st["attack"]; player.defense=st["defense"]
            player.xp=st["xp"]; player.level=st["level"]; player.coins=st["coins"]
            player.potions=st["potions"]; player.soul=st["soul"]
        player.memory_fragments=fragments.size()
    deaths_in_level=0
    player.defeated=false; player.health=player.max_health
    player.velocity=Vector2.ZERO
    dialogue_panel.visible=false
    _hide_lose_screen()
    _show_loading(AREA_NAMES[area_index])
    build_area()                       # respawns every enemy, pickup and NPC of this level
    update_hud()
    save_game(true)
    _message("Level reset. Try again!")

func _on_player_respawn():
    if deaths_in_level>=MAX_DEATHS_PER_LEVEL:
        _reset_level()
        return
    player.defeated=false; player.health=player.max_health; player.global_position=player_start
    player.velocity=Vector2.ZERO
    player.set_physics_process(true); dialogue_panel.visible=false
    _hide_lose_screen()
    _message("Respawned at checkpoint. Progress preserved.  ("+str(MAX_DEATHS_PER_LEVEL-deaths_in_level)+" death(s) left before the level resets)")

func toggle_pause():
    if not game_started: return
    paused=not paused
    pause_panel.visible=paused
    if not paused: dialogue_panel.visible=false
    get_tree().paused=paused

func toggle_inventory():
    if not game_started: return
    inv_panel.visible=not inv_panel.visible
    if area_label: area_label.visible=not inv_panel.visible
    paused=inv_panel.visible
    get_tree().paused=paused

func update_hud():
    if not player or not is_instance_valid(player): return
    hud_labels["lv"].text="LV  "+str(player.level)
    hud_labels["xp"].text="XP  "+str(player.xp)+"/"+str(player.level*100)
    hud_labels["coins"].text="COINS  "+str(player.coins)
    hud_labels["potions"].text="POTIONS  "+str(player.potions)
    hud_labels["soul"].text="SOUL  "+str(int(player.soul))
    hud_labels["hp"].text="HP  "+str(int(player.health))+"/"+str(int(player.max_health))
    if area_index==5 and bool(flags.get("grave_king_defeated",false)):
        info_labels[0].text="TALK TO ELDER MARLOCK"
    else:
        info_labels[0].text="ENEMIES LEFT: "+str(_enemies_left()+_tutorial_held()+(1 if (BOSS_BY_AREA.has(area_index) and not boss_spawned and not cleared_areas.has(area_index)) else 0))
    info_labels[1].text="MEMORIES: "+str(fragments.size())+"/8"
    info_labels[2].text="[E] interact"
    area_label.text=AREA_NAMES[area_index].to_upper()
    if player.defeated and dialogue_panel.visible:
        dialogue_panel.visible=false   # the YOU LOSE screen replaces the old dialogue box

func _play_sfx(filename:String):
    if sfx_players.is_empty(): return
    var stream=GA.get_asset("res://assets/audio/"+filename)
    if stream==null: return
    var p:AudioStreamPlayer=sfx_players[sfx_index]
    sfx_index=(sfx_index+1)%sfx_players.size()
    p.stream=stream
    p.play()

# ---- Stage 1 tutorial (scripts/tutorial.gd) ---------------------------------------------------------
func _start_tutorial():
    _stop_tutorial()
    tutorial=TutorialScript.new()
    add_child(tutorial)
    tutorial.begin(self,player)

func _stop_tutorial():
    if is_instance_valid(tutorial): tutorial.abort()   # hands the frozen enemies back before they are cleaned up
    tutorial=null

func _tutorial_panel_up()->bool:
    return is_instance_valid(tutorial) and tutorial.layer.visible

func _tutorial_held()->int:
    return tutorial.held.size() if is_instance_valid(tutorial) else 0

func _message(text_value:String):
    message_text=text_value; message_time=3.2
    _show_banner(text_value)

func save_game(silent:bool=false):
    if not player or not is_instance_valid(player): return
    var data={"area":area_index,"health":player.health,"max_health":player.max_health,"attack":player.attack_power,"defense":player.defense,"xp":player.xp,"level":player.level,"coins":player.coins,"potions":player.potions,"soul":player.soul,"fragments":fragments,"cleared":cleared_areas,"flags":flags}
    var f=FileAccess.open(save_path,FileAccess.WRITE)
    if f:
        f.store_string(JSON.stringify(data))
        f.close()
    if not silent: _message("Game saved.")

func _load_data():
    if not FileAccess.file_exists(save_path): _message("No save file found. Starting a new adventure."); return
    var f=FileAccess.open(save_path,FileAccess.READ)
    if f==null: return
    var parsed=JSON.parse_string(f.get_as_text())
    f.close()
    if typeof(parsed)!=TYPE_DICTIONARY: return
    area_index=clamp(int(parsed.get("area",0)),0,5)
    var saved_flags=parsed.get("flags",{})
    if typeof(saved_flags)==TYPE_DICTIONARY:
        for k in saved_flags.keys(): flags[k]=saved_flags[k]
    fragments=parsed.get("fragments",[])
    cleared_areas=parsed.get("cleared",[])
    for i in range(cleared_areas.size()): cleared_areas[i]=int(cleared_areas[i])
    if player and is_instance_valid(player):
        player.max_health=int(parsed.get("max_health",100)); player.health=int(parsed.get("health",100))
        player.attack_power=int(parsed.get("attack",18)); player.defense=int(parsed.get("defense",3))
        player.xp=int(parsed.get("xp",0)); player.level=int(parsed.get("level",1))
        player.coins=int(parsed.get("coins",0)); player.potions=int(parsed.get("potions",3)); player.soul=float(parsed.get("soul",100.0))
        player.memory_fragments=fragments.size()
    _message("Save loaded.")

func quit_game():
    get_tree().quit()

func _draw():
    if not game_started: return
    # soft ground shade under the walkable line (flames, name plates and echo objects are scenes now: scenes/props/*.tscn)
    draw_rect(Rect2(0,GROUND_Y+22,world_width,540.0-GROUND_Y-22),Color(0.02,0.025,0.04,0.5))

## Message banner: white text, then the reward part (from the first "+") in gold, inside a red frame.
func _show_banner(text_value:String):
    var up=text_value.to_upper()
    var cut=up.find("  +")
    var part1=up if cut<0 else up.substr(0,cut)
    var part2="" if cut<0 else up.substr(cut+2)
    var f=GA.get_asset(HUD_FONT)
    var fs=12
    var w1=f.get_string_size(part1,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x if f else 8.0*part1.length()
    var w2=f.get_string_size(part2,HORIZONTAL_ALIGNMENT_LEFT,-1,fs).x if (f and part2!="") else 0.0
    var gap=14.0 if part2!="" else 0.0
    var total=w1+gap+w2
    var start=floorf((640.0-total)*0.5)
    message_label.text=part1
    message_label.position.x=160.0+start
    message_label.size.x=w1+6.0
    message_label2.text=part2
    message_label2.position=Vector2(floorf(w1+gap),0)
    message_label2.size=Vector2(w2+10.0,22)
    var fw=floorf((total+56.0)/2.0)*2.0
    message_frame.size=Vector2(fw,26)
    message_frame.position=Vector2(floorf((640.0-fw)*0.5-start),-2)
    message_frame.visible=false   # no background plate: text only (set to true to bring the banner frame back)

## Ornate banner frame: dark plate, 2px border, pointed end caps with gems, optional cross/diamond centre ornaments,
## optional gem separators (x positions) for segmented bars.
func _draw_banner(c:Control,sz:Vector2,edge:Color,gem:Color,centre_orn:bool,seps:Array):
    var w=sz.x; var h=sz.y
    var dark=edge.darkened(0.55)
    var plate=Color(0.02,0.015,0.05,0.93)
    c.draw_rect(Rect2(10,0,w-20,h),plate)
    # end caps (pointed)
    c.draw_colored_polygon(PackedVector2Array([Vector2(12,0),Vector2(0,h*0.5),Vector2(12,h)]),plate)
    c.draw_colored_polygon(PackedVector2Array([Vector2(w-12,0),Vector2(w,h*0.5),Vector2(w-12,h)]),plate)
    # border
    c.draw_rect(Rect2(12,0,w-24,2),edge); c.draw_rect(Rect2(12,h-2,w-24,2),edge)
    c.draw_rect(Rect2(14,2,w-28,1),dark); c.draw_rect(Rect2(14,h-3,w-28,1),dark)
    c.draw_line(Vector2(12,0),Vector2(0,h*0.5),edge,2.0); c.draw_line(Vector2(0,h*0.5),Vector2(12,h),edge,2.0)
    c.draw_line(Vector2(w-12,0),Vector2(w,h*0.5),edge,2.0); c.draw_line(Vector2(w,h*0.5),Vector2(w-12,h),edge,2.0)
    # gems at both ends and on separators
    var gem_xs=[10.0,w-10.0]
    for sx in seps: gem_xs.append(float(sx))
    for gx in gem_xs:
        var cy=h*0.5
        c.draw_colored_polygon(PackedVector2Array([Vector2(gx,cy-9),Vector2(gx+6,cy),Vector2(gx,cy+9),Vector2(gx-6,cy)]),dark)
        c.draw_colored_polygon(PackedVector2Array([Vector2(gx,cy-7),Vector2(gx+4,cy),Vector2(gx,cy+7),Vector2(gx-4,cy)]),gem)
        c.draw_rect(Rect2(gx-1,cy-3,1,2),Color(1,0.75,0.75,0.9))
    if centre_orn:
        var mx=w*0.5
        # top cross
        c.draw_rect(Rect2(mx-1,-9,2,11),Color(0.75,0.78,0.9)); c.draw_rect(Rect2(mx-4,-6,8,2),Color(0.75,0.78,0.9))
        c.draw_rect(Rect2(mx-1,-5,2,2),gem)
        # bottom diamond
        c.draw_colored_polygon(PackedVector2Array([Vector2(mx,h-1),Vector2(mx+6,h+4),Vector2(mx,h+10),Vector2(mx-6,h+4)]),dark)
        c.draw_colored_polygon(PackedVector2Array([Vector2(mx,h+1),Vector2(mx+4,h+4),Vector2(mx,h+8),Vector2(mx-4,h+4)]),gem)

## Retro pixel banner: everything is built from whole-pixel rectangles (no smooth diagonals).
func _px_diamond(c:Control,cx:float,cy:float,r:int,col:Color):
    for dy in range(-r,r+1):
        var half=r-absi(dy)
        c.draw_rect(Rect2(cx-half,cy+dy,half*2+1,1),col)

func _draw_pixel_banner(c:Control,sz:Vector2,edge:Color,gem:Color):
    var w=floorf(sz.x); var h=26.0
    var dark=Color(0.34,0.03,0.07)
    var plate=Color(0.02,0.015,0.05,0.95)
    var cap=12.0
    # plate + stepped arrow-head end caps
    c.draw_rect(Rect2(cap,0,w-cap*2.0,h),plate)
    for r in range(13):
        var inset=float(absi(r-6))*2.0          # 12 px at the top/bottom rows, 0 at the middle row
        c.draw_rect(Rect2(inset,r*2.0,cap-inset,2),plate)
        c.draw_rect(Rect2(w-cap,r*2.0,cap-inset,2),plate)
        c.draw_rect(Rect2(inset,r*2.0,2,2),edge)
        c.draw_rect(Rect2(w-inset-2.0,r*2.0,2,2),edge)
    # top / bottom borders: bright outer line + dark inner line
    c.draw_rect(Rect2(cap,0,w-cap*2.0,2),edge); c.draw_rect(Rect2(cap,h-2.0,w-cap*2.0,2),edge)
    c.draw_rect(Rect2(cap,2,w-cap*2.0,2),dark); c.draw_rect(Rect2(cap,h-4.0,w-cap*2.0,2),dark)
    # small pixel gems near both ends
    for gx in [14.0,w-15.0]:
        _px_diamond(c,gx,h*0.5,4,Color(0.3,0.02,0.05))
        _px_diamond(c,gx,h*0.5,3,gem)
        c.draw_rect(Rect2(gx-1,h*0.5-2,1,1),Color(1,0.8,0.8))
    # top cross + bottom diamond ornaments
    var mx=floorf(w*0.5)
    var steel=Color(0.72,0.76,0.9)
    c.draw_rect(Rect2(mx-1,-7,2,8),steel); c.draw_rect(Rect2(mx-3,-5,6,2),steel)
    _px_diamond(c,mx,h+4,4,Color(0.3,0.02,0.05))
    _px_diamond(c,mx,h+4,3,gem)
