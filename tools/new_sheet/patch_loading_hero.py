"""Rebuilds the hero (idle / walk / run) SpriteFrames of scenes/loading_screen.tscn from the current undead_warrior sheet.
Run after build_player_red_knight.py:  python3 tools/new_sheet/patch_loading_hero.py"""
import json, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sd = open(os.path.join(ROOT, 'scripts/sprite_defs.gd'), encoding='utf-8').read()
SH = json.loads(sd[sd.index('const SHEETS := ') + 16: sd.rindex('}') + 1])['undead_warrior']
fw, fh = SH['fw'], SH['fh']
P = os.path.join(ROOT, 'scenes/loading_screen.tscn'); t = open(P, encoding='utf-8').read()
subs, anims, n_new = [], [], 0
for name in ('idle', 'walk', 'run'):
    a = SH['anims'][name]; fr = []
    for c in range(a['n']):
        subs.append('[sub_resource type="AtlasTexture" id="Atlas_%s_%d"]\natlas = ExtResource("4_sheet")\nregion = Rect2(%d, %d, %d, %d)\n' % (name, c, c * fw, a['row'] * fh, fw, fh))
        fr.append('{\n"duration": 1.0,\n"texture": SubResource("Atlas_%s_%d")\n}' % (name, c)); n_new += 1
    anims.append('{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n"speed": %s\n}' % (', '.join(fr), name, float(a['fps'])))
block = '\n'.join(subs) + '\n[sub_resource type="SpriteFrames" id="SpriteFrames_hero"]\nanimations = [%s]\n\n' % ', '.join(anims)
a0 = t.index('[sub_resource type="AtlasTexture" id="Atlas_idle_0"]'); a1 = t.index('[node name="LoadingScreen"')
old_n = len(re.findall(r'\[sub_resource type="AtlasTexture" id="Atlas_', t[a0:a1]))
t = t[:a0] + block + t[a1:]
m = re.match(r'\[gd_scene load_steps=(\d+)', t); t = t.replace(m.group(0), '[gd_scene load_steps=%d' % (int(m.group(1)) - old_n + n_new), 1)
off = fh * 0.5 - SH['gy']
t = re.sub(r'(name="HeroSprite".*?offset = Vector2\()[^)]*\)', lambda mm: mm.group(1) + '0, %.1f)' % off, t, count=1, flags=re.S)
open(P, 'w', encoding='utf-8').write(t); print('hero frames', old_n, '->', n_new, 'offset', off)
