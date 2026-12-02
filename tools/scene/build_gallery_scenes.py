"""Writes the editor gallery scenes in scenes/showcase/.
  characters_gallery.tscn  - all 16 character scenes (scenes/characters/*.tscn) instanced side by side
  maps_gallery.tscn        - the six area backgrounds (1800x540) + title / loading art
  other_assets_gallery.tscn- tiles, items sheet, HUD and UI images
Run from the project folder:  python3 tools/scene/build_gallery_scenes.py   (overwrites hand edits to these 3 scenes)
These galleries are for viewing/editing assets in the Godot editor. Gameplay data (enemy/NPC/memory markers, ground,
exits) stays in scenes/main.tscn; character animation edits in scenes/characters/*.tscn DO change the game."""
import os
from PIL import Image
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
OUT = os.path.join(ROOT, 'scenes', 'showcase')

def f(v): return ('%.3f' % v).rstrip('0').rstrip('.')

class Scene:
    def __init__(self, root):
        self.ext = []; self.nodes = []; self.root = root
        self.nodes.append('[node name="%s" type="Node2D"]\n' % root)
    def E(self, typ, path):
        for i, (t, p) in enumerate(self.ext):
            if p == path: return i + 1
        self.ext.append((typ, path)); return len(self.ext)
    def add(self, name, typ, props, parent='.', instance=None):
        if instance:
            h = '[node name="%s" parent="%s" instance=ExtResource("%d")]\n' % (name, parent, self.E('PackedScene', instance))
        else:
            h = '[node name="%s" type="%s" parent="%s"]\n' % (name, typ, parent)
        self.nodes.append(h + ''.join('%s = %s\n' % kv for kv in props) + '')
    def label(self, text, x, y, w=240, size=14, parent='.', name=None):
        nm = name or ('Label_' + ''.join(c for c in text if c.isalnum())[:24])
        self.add(nm, 'Label', [('offset_left', f(x)), ('offset_top', f(y)), ('offset_right', f(x + w)), ('offset_bottom', f(y + 24)),
                               ('theme_override_font_sizes/font_size', str(size)), ('text', '"%s"' % text), ('horizontal_alignment', '1')], parent)
    def sprite(self, name, tex, x, y, s=1.0, parent='.', centered=True, z=0):
        p = [('position', 'Vector2(%s, %s)' % (f(x), f(y)))]
        if z: p.insert(0, ('z_index', str(z)))
        if s != 1.0: p.append(('scale', 'Vector2(%s, %s)' % (f(s), f(s))))
        p.append(('texture', 'ExtResource("%d")' % self.E('Texture2D', tex)))
        if not centered: p.append(('centered', 'false'))
        p.append(('texture_filter', '1'))
        self.add(name, 'Sprite2D', p, parent)
    def write(self, fn):
        head = '[gd_scene load_steps=%d format=3]\n\n' % (len(self.ext) + 1)
        for i, (t, p) in enumerate(self.ext):
            head += '[ext_resource type="%s" path="%s" id="%d"]\n' % (t, p, i + 1)
        open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(head + '\n' + '\n'.join(self.nodes))

# ---------------------------------------------------------------- characters
chars = [
 ('Player',      ['undead_warrior']),
 ('NPCs',        ['village_guard', 'lysa', 'nino', 'elder_marlock', 'miles']),
 ('Enemies',     ['skeleton', 'zombie', 'slime', 'grave_slime', 'ghoul', 'bone_archer', 'wraith', 'undead_knight', 'necromancer']),
 ('Boss',        ['grave_king']),
]
names = {'undead_warrior': 'Undead Warrior (player)', 'village_guard': 'Village Guard', 'lysa': 'Lysa', 'nino': 'Nino the Merchant',
         'elder_marlock': 'Elder Marlock', 'miles': 'Miles the Great', 'skeleton': 'Skeleton', 'zombie': 'Zombie', 'slime': 'Slime',
         'grave_slime': 'Grave Slime', 'ghoul': 'Ghoul', 'bone_archer': 'Bone Archer', 'wraith': 'Wraith',
         'undead_knight': 'Undead Knight', 'necromancer': 'Necromancer', 'grave_king': 'Grave King (boss)'}
s = Scene('CharactersGallery')
s.add('Instructions', 'Label', [('offset_left', '20'), ('offset_top', '-70'), ('offset_right', '1900'), ('offset_bottom', '-10'),
      ('theme_override_font_sizes/font_size', '18'),
      ('text', '"CHARACTER GALLERY - every character is a real scene in scenes/characters/. Select a character, right-click > Open in Editor, then select Animated > SpriteFrames panel to edit frames, fps, loop. Those edits change the game."')])
y0 = 0; GAP_X = 320; GAP_Y = 380; per_row = 6
allc = [(g, c) for g, cs in chars for c in cs]
for i, (grp, cid) in enumerate(allc):
    col = i % per_row; row = i // per_row
    x = 200 + col * GAP_X; y = 260 + row * GAP_Y
    s.add(cid, '', [('position', 'Vector2(%d, %d)' % (x, y))], '.', instance='res://scenes/characters/%s.tscn' % cid)
    s.add('GroundLine_' + cid, 'ColorRect', [('offset_left', str(x - 140)), ('offset_top', str(y)), ('offset_right', str(x + 140)), ('offset_bottom', str(y + 2)),
          ('mouse_filter', '2'), ('color', 'Color(1, 0.2, 0.2, 0.7)')])
    s.label('%s  [%s]' % (names[cid], grp), x - 150, y + 8, 300, 14, name='Name_' + cid)
s.write('characters_gallery.tscn')

# ---------------------------------------------------------------- maps
maps = [('Area 0 - Forgotten Graveyard', 'forgotten_graveyard'), ('Area 1 - Abandoned Village', 'abandoned_village'),
        ('Area 2 - Dark Forest', 'dark_forest'), ('Area 3 - Underground Cave', 'underground_cave'),
        ('Area 4 - Cursed Castle', 'cursed_castle'), ('Area 5 - Final Arena', 'final_arena')]
s = Scene('MapsGallery')
s.add('Instructions', 'Label', [('offset_left', '20'), ('offset_top', '-60'), ('offset_right', '2400'), ('offset_bottom', '-10'),
      ('theme_override_font_sizes/font_size', '18'),
      ('text', '"MAP GALLERY - the six playable area backgrounds (1800x540 each, shown at 50%). Replace a PNG in assets/backgrounds/ (keep 1800x540) and the game uses it. Enemies, NPCs, memory pickups, exits and the ground of each area are editable markers in scenes/main.tscn > World > Areas."')])
for i, (title, bid) in enumerate(maps):
    col = i % 2; row = i // 2
    x = 450 + col * 960; y = 135 + row * 340
    s.sprite('Map_' + bid, 'res://assets/backgrounds/%s.png' % bid, x, y, 0.5)
    s.label(title, x - 200, y + 138, 400, 16, name='Title_' + bid)
s.sprite('TitleScreen', 'res://assets/backgrounds/title_screen.png', 450 + 960 * 2 + 40, 135, 0.25)
s.label('Title screen (1920x1080 at 25%)', 450 + 960 * 2 - 160, 135 + 138, 400, 14, name='Title_TitleScreen')
s.sprite('LoadingScreen', 'res://assets/backgrounds/loading_screen.png', 450 + 960 * 2 + 40, 475, 0.25)
s.label('Loading screen', 450 + 960 * 2 - 160, 475 + 138, 400, 14, name='Title_LoadingScreen')
s.write('maps_gallery.tscn')

# ---------------------------------------------------------------- other assets
s = Scene('OtherAssetsGallery')
s.add('Instructions', 'Label', [('offset_left', '0'), ('offset_top', '-60'), ('offset_right', '1800'), ('offset_bottom', '-10'),
      ('theme_override_font_sizes/font_size', '18'),
      ('text', '"OTHER ASSETS - tiles, items and UI art. All are plain PNG files in assets/; select a Sprite2D and change Texture in the Inspector, or edit the PNG itself."')])
s.sprite('DarkTiles16', 'res://assets/tiles/dark_tiles_16.png', 0, 40, 3.0, centered=False)
s.label('assets/tiles/dark_tiles_16.png (16px tiles, 3x)', 0, 245, 576, 14, name='L_tiles')
s.sprite('ItemsSheet', 'res://assets/sprites/items_sheet.png', 640, 40, 2.0, centered=False)
s.label('assets/sprites/items_sheet.png (2x)', 640, 300, 512, 14, name='L_items')
ui = ['hud_top', 'hud_hp', 'hud_hp_fill', 'dialogue_frame', 'btn_normal', 'btn_hover', 'btn_pressed', 'hud_icon_xp', 'hud_icon_coin',
      'hud_icon_potion', 'hud_icon_soul', 'loading_bar_back', 'loading_bar_fill', 'loading_bar_frame', 'loading_divider', 'loading_logo', 'title_logo']
x = 0; y = 400; rowh = 0
for u in ui:
    w, h = Image.open(os.path.join(ROOT, 'assets', 'ui', u + '.png')).size
    sc = min(1.0, 380.0 / w, 200.0 / h) if max(w, h) > 200 else (2.0 if max(w, h) < 80 else 1.0)
    dw, dh = w * sc, h * sc
    if x + dw > 1800: x = 0; y += rowh + 50; rowh = 0
    s.sprite('UI_' + u, 'res://assets/ui/%s.png' % u, x, y, sc, centered=False)
    s.label(u + '.png', x, y + dh + 4, max(dw, 140), 12, name='L_' + u)
    x += max(dw, 140) + 30; rowh = max(rowh, dh)
s.write('other_assets_gallery.tscn')
print('galleries written')
