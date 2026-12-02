"""Writes scenes/characters/<id>.tscn for every sheet in scripts/sprite_defs.gd.
Each scene = Node2D + AnimatedSprite2D ("Animated") whose SpriteFrames are cut from the sprite-sheet PNG (AtlasTexture per frame).
In the Godot editor: open the scene, select Animated -> SpriteFrames panel: change speed (fps), loop, add/remove/reorder frames.
At run time scripts/anim_sprite.gd reads these SpriteFrames (row, frame count, fps, loop), so the edits change the game.
Run from the project folder:  python3 tools/scene/build_character_scenes.py   (overwrites hand edits!)"""
import json,os
ROOT=os.path.join(os.path.dirname(__file__),'..','..')
sd=open(os.path.join(ROOT,'scripts','sprite_defs.gd'),encoding='utf-8').read()
SHEETS=json.loads(sd[sd.index('const SHEETS := ')+16:sd.rindex('}')+1])
UP=2.0
def f(v): return ('%.4f'%v).rstrip('0').rstrip('.')
for sid,sh in SHEETS.items():
    fw,fh=sh['fw'],sh['fh']; sub=[]; anims=[]; n_at=0
    for name,a in sh['anims'].items():
        fr=[]
        for c in range(int(a['n'])):
            n_at+=1; sub.append('[sub_resource type="AtlasTexture" id="AtlasTexture_%d"]\natlas = ExtResource("1")\nregion = Rect2(%d, %d, %d, %d)\n'%(n_at,c*fw,int(a['row'])*fh,fw,fh))
            fr.append('{\n"duration": 1.0,\n"texture": SubResource("AtlasTexture_%d")\n}'%n_at)
        anims.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n"speed": %s\n}'%(', '.join(fr),'true' if a.get('loop') else 'false',name,f(float(a['fps']))))
    s=float(sh.get('scale',1.25))/UP
    out='[gd_scene load_steps=%d format=3]\n\n[ext_resource type="Texture2D" path="%s" id="1"]\n\n'%(n_at+2,sh['path'])
    out+='\n'.join(sub)+'\n[sub_resource type="SpriteFrames" id="SpriteFrames_1"]\nanimations = [%s]\n\n'%', '.join(anims)
    out+='[node name="%s" type="Node2D"]\n\n'%sid
    out+='[node name="Animated" type="AnimatedSprite2D" parent="."]\nscale = Vector2(%s, %s)\ntexture_filter = %d\nsprite_frames = SubResource("SpriteFrames_1")\nanimation = &"idle"\nautoplay = "idle"\noffset = Vector2(%s, %s)\n'%(f(s),f(s),1 if sh.get('filter')=='nearest' else 2,f(fw*0.5-sh['cx']),f(fh*0.5-sh['gy']))
    open(os.path.join(ROOT,'scenes','characters',sid+'.tscn'),'w',encoding='utf-8').write(out)
    print(sid,n_at,'frames')
