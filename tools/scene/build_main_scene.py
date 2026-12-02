"""Regenerates scenes/main.tscn (the editable scene tree).

Run from the project folder:  python3 tools/scene/build_main_scene.py
You normally do NOT need this: open scenes/main.tscn in the Godot editor and edit the nodes directly.
The geometry below mirrors the constants in scripts/main.gd (HUD_SCALE, DLG_W, GROUND_Y ...).
"""
from PIL import Image
import os
ROOT=os.path.join(os.path.dirname(__file__),'..','..')
def size(p): return Image.open(os.path.join(ROOT,p.replace('res://',''))).size

HUD_SCALE=0.34; ART=0.84; DLG_W=548.0; WORLD_W=1800.0; GROUND_Y=475.0
HUD_FONT="res://assets/fonts/DejaVuSerifCondensed-Bold.ttf"
ext=[]; sub=[]
def E(typ,path):
    for i,(t,p,_) in enumerate(ext):
        if p==path: return i+1
    ext.append((typ,path,len(ext)+1)); return len(ext)
def f(v): return ('%.3f'%v).rstrip('0').rstrip('.')
nodes=[]
def node(name,typ,parent=None,props=None,extra=''):
    h='[node name="%s" type="%s"'%(name,typ)
    if parent is not None: h+=' parent="%s"'%parent
    h+=extra+']'
    nodes.append(h+'\n'+''.join('%s = %s\n'%(k,v) for k,v in (props or [])))
def rect(x,y,w,h): return [('layout_mode','0'),('offset_left',f(x)),('offset_top',f(y)),('offset_right',f(x+w)),('offset_bottom',f(y+h))]
def full(): return [('layout_mode','3'),('anchors_preset','15'),('anchor_right','1.0'),('anchor_bottom','1.0'),('grow_horizontal','2'),('grow_vertical','2')]
def X(typ,path): return 'ExtResource("%d")'%E(typ,path)

main_script=X('Script','res://scripts/main.gd')
node('AwakeningFromTheDead','Node2D',None,[('script',main_script)])
# --- title art (shown on the title menu)
tw,th=size('assets/backgrounds/title_screen.png'); cover=max(960.0/tw,540.0/th)
node('TitleBackground','Sprite2D','.',[('z_index','-30'),('position','Vector2(480, 270)'),('scale','Vector2(%s, %s)'%(f(cover),f(cover))),('texture',X('Texture2D','res://assets/backgrounds/title_screen.png'))])
# --- world (edit the level here)
node('World','Node2D','.')
bw,bh=size('assets/backgrounds/forgotten_graveyard.png')
node('Background','Sprite2D','World',[('z_index','-20'),('position','Vector2(%s, 270)'%f(bw/2)),('texture',X('Texture2D','res://assets/backgrounds/forgotten_graveyard.png'))])
sub.append('[sub_resource type="RectangleShape2D" id="RectangleShape2D_ground"]\nsize = Vector2(%s, 60)\n'%f(WORLD_W))
node('Ground','StaticBody2D','World',[('position','Vector2(%s, %s)'%(f(WORLD_W/2),f(GROUND_Y+30)))])
node('CollisionShape2D','CollisionShape2D','World/Ground',[('shape','SubResource("RectangleShape2D_ground")')])
node('PlayerStart','Marker2D','World',[('position','Vector2(120, 430)')])
nodes.append('[node name="Preview" parent="World/PlayerStart" instance=ExtResource("%d")]\nposition = Vector2(0, 0)\n'%E('PackedScene','res://scenes/characters/undead_warrior.tscn'))
node('Tag','Label','World/PlayerStart',[('offset_left','-80.0'),('offset_top','-190'),('offset_right','80.0'),('offset_bottom','-170'),('theme_override_font_sizes/font_size','11'),('text','"Player start (Undead Warrior)"'),('horizontal_alignment','1')])
# --- per-area content (enemy / NPC / memory / exit markers) -- everything here can be dragged in the editor
import json,re
_sd=open(os.path.join(ROOT,'scripts','sprite_defs.gd'),encoding='utf-8').read()
SHEETS=json.loads(_sd[_sd.index('const SHEETS := ')+len('const SHEETS := '):_sd.rindex('}')+1])
_md=open(os.path.join(ROOT,'scripts','main.gd'),encoding='utf-8').read()
AREAS=["Forgotten Graveyard","Abandoned Village","Dark Forest","Underground Cave","Cursed Castle","Final Arena"]
POOLS=[["Skeleton","Zombie"],["Zombie","Skeleton","Ghoul"],["Skeleton","Ghoul","Wraith","Zombie"],["Slime","Bone Archer","Ghoul","Necromancer"],["Undead Knight","Wraith","Necromancer","Bone Archer"],["Undead Knight","Ghoul","Wraith","Necromancer","Bone Archer"]]
SHEET_OF={"Skeleton":"skeleton","Zombie":"zombie","Slime":"slime","Ghoul":"ghoul","Bone Archer":"bone_archer","Wraith":"wraith","Undead Knight":"undead_knight","Necromancer":"necromancer","Grave King":"grave_king","Village Guard":"village_guard","Lysa":"lysa","Niño the Merchant":"nino","Elder Marlock":"elder_marlock","Miles the Great":"miles"}
NPCS={0:[("Grave Echo",680)],1:[("Village Guard",360),("Lysa",560),("Niño the Merchant",790),("Elder Marlock",1020),("Miles the Great",1300)],2:[("Memory Shrine",1250)],3:[("Ritual Record",1350)],4:[("Throne Key",1480)]}
TEXT={}
for m in re.finditer(r'_add_npc\("([^"]+)",\d+,"([^"]*)"\)',_md): TEXT[m.group(1)]=m.group(2)
BGS=['res://assets/backgrounds/'+n+'.png' for n in ['forgotten_graveyard','abandoned_village','dark_forest','underground_cave','cursed_castle','final_arena']]
MEM={0:[550,1050],1:[1480],2:[820,1250],3:[600,1100],4:[750],5:[]}
def q(t): return '"'+t.replace('\\','\\\\').replace('"','\\"')+'"'
def preview(parent,name,kind,dy=0):
    sid=SHEET_OF.get(kind)
    if not sid: return
    i=E('PackedScene','res://scenes/characters/%s.tscn'%sid)
    nodes.append('[node name="Preview" parent="%s" instance=ExtResource("%d")]\nposition = Vector2(0, %s)\n'%(parent,i,f(dy)))
def tag(parent,text,y=-150):
    node('Tag','Label',parent,[('offset_left','-60.0'),('offset_top',f(y)),('offset_right','60.0'),('offset_bottom',f(y+20)),('theme_override_font_sizes/font_size','11'),('text',q(text)),('horizontal_alignment','1')])
node('Areas','Node2D','World')
for i,an in enumerate(AREAS):
    ap='World/Areas/Area%d'%i
    # every area is VISIBLE in the editor, stacked top-to-bottom (640 px apart) so all six maps can be selected and edited at once.
    # All child positions are LOCAL, so this offset does not change the game (the game hides World/Areas at run time).
    node('Area%d'%i,'Node2D','World/Areas',[('position','Vector2(0, %d)'%(i*640)),('metadata/area_index',str(i)),('metadata/area_name',q(an))])
    node('AreaTitle','Label',ap,[('offset_left','8.0'),('offset_top','-34.0'),('offset_right','900.0'),('offset_bottom','-4.0'),('theme_override_font_sizes/font_size','22'),('text',q('AREA %d - %s   (1800 x 540)'%(i,an)))])
    node('Background','Sprite2D',ap,[('z_index','-20'),('position','Vector2(900, 270)'),('texture',X('Texture2D',BGS[i]))])
    node('GroundLine','ColorRect',ap,[('z_index','-10'),('offset_left','0.0'),('offset_top',f(GROUND_Y)),('offset_right',f(WORLD_W)),('offset_bottom',f(GROUND_Y+3)),('mouse_filter','2'),('color','Color(1, 0.2, 0.2, 0.7)')])
    # enemies: marker = feet position; metadata/kind = enemy type (see scripts/enemy.gd KINDS)
    node('Enemies','Node2D',ap)
    cnt=6+i; xs,xe=380.0,WORLD_W-180.0; step=(xe-xs)/float(max(cnt-1,1))
    for k in range(cnt):
        kind=POOLS[i][k%len(POOLS[i])]; nm='Enemy%02d_%s'%(k+1,kind.replace(' ',''))
        node(nm,'Marker2D',ap+'/Enemies',[('position','Vector2(%s, %s)'%(f(xs+k*step),f(GROUND_Y))),('gizmo_extents','14.0'),('metadata/kind',q(kind))])
        preview(ap+'/Enemies/'+nm,nm,kind); tag(ap+'/Enemies/'+nm,kind,-190)
    if i==5:
        node('Boss','Marker2D',ap,[('position','Vector2(1250, 465)'),('gizmo_extents','20.0'),('metadata/kind','"Grave King"')])
        preview(ap+'/Boss','Boss','Grave King',10); tag(ap+'/Boss','Grave King (boss)',-290)
    # NPCs / interactable objects: metadata/display_name + metadata/text (dialogue)
    if i in NPCS:
        node('NPCs','Node2D',ap)
        for nm,x in NPCS[i]:
            sn='NPC_'+re.sub(r'[^A-Za-z]','',nm.replace('ñ','n'))
            node(sn,'Marker2D',ap+'/NPCs',[('position','Vector2(%d, %s)'%(x,f(GROUND_Y))),('gizmo_extents','14.0'),('metadata/display_name',q(nm)),('metadata/text',q(TEXT.get(nm,'')))])
            preview(ap+'/NPCs/'+sn,sn,nm); tag(ap+'/NPCs/'+sn,nm,-200 if nm in SHEET_OF else -110)
    # memory fragments
    if MEM[i]:
        node('Memories','Node2D',ap)
        for k,x in enumerate(MEM[i]):
            sn='Memory%02d'%(k+1)
            node(sn,'Marker2D',ap+'/Memories',[('position','Vector2(%d, %s)'%(x,f(GROUND_Y))),('gizmo_extents','12.0')])
            nodes.append('[node name="Preview" type="Sprite2D" parent="%s"]\nposition = Vector2(0, -26)\nscale = Vector2(1.5, 1.5)\ntexture = %s\nregion_enabled = true\nregion_rect = Rect2(128, 64, 32, 32)\ntexture_filter = 1\n'%(ap+'/Memories/'+sn,X('Texture2D','res://assets/sprites/items_sheet.png')))
            tag(ap+'/Memories/'+sn,'memory fragment',-60)
    node('Exit','Marker2D',ap,[('position','Vector2(%s, %s)'%(f(WORLD_W-75),f(GROUND_Y))),('gizmo_extents','30.0')]); tag(ap+'/Exit','exit -> next area',-60)
# --- UI
node('UI','CanvasLayer','.')
node('Root','Control','UI',full()+[('mouse_filter','2')])
node('HUD','Control','UI/Root',rect(20,10,0,0)+[('mouse_filter','2')])
def hp(mx,my): return ((mx-20.0)*HUD_SCALE,(my-40.0)*HUD_SCALE)
def tex(name,path,pos):
    w,h=size(path.replace('res://',''))
    k=HUD_SCALE/ART
    node(name,'TextureRect','UI/Root/HUD',rect(pos[0],pos[1],w*k,h*k)+[('mouse_filter','2'),('texture',X('Texture2D',path)),('expand_mode','1'),('stretch_mode','0')])
tex('TopBar','res://assets/ui/hud_top.png',(0,0))
tex('HPFrame','res://assets/ui/hud_hp.png',hp(30,195))
tex('IconXP','res://assets/ui/hud_icon_xp.png',hp(395,100))
tex('IconCoin','res://assets/ui/hud_icon_coin.png',hp(712,100))
tex('IconPotion','res://assets/ui/hud_icon_potion.png',hp(1000,95))
tex('IconSoul','res://assets/ui/hud_icon_soul.png',hp(1328,95))
k=HUD_SCALE/ART; bx,by=hp(30,195)
sub.append('[sub_resource type="StyleBoxEmpty" id="StyleBoxEmpty_hp"]\n')
node('HealthBar','ProgressBar','UI/Root/HUD',rect(bx+140*k,by+28*k,574*k,52*k)+[('theme_override_styles/background','SubResource("StyleBoxEmpty_hp")'),('theme_override_styles/fill','SubResource("StyleBoxEmpty_hp")'),('value','100.0'),('show_percentage','false')])
node('HPFill','Control','UI/Root/HUD/HealthBar',full()+[('mouse_filter','2')])
k2=HUD_SCALE/0.42
def label(key,text,mx,my,w,center=False):
    x,y=hp(mx,my); y-=12
    props=rect(x,y,w*k2,24)+[('theme_override_colors/font_color','Color(0.88, 0.92, 1, 1)'),('theme_override_colors/font_outline_color','Color(0, 0, 0, 0.95)'),('theme_override_constants/outline_size','2'),('theme_override_fonts/font',X('FontFile',HUD_FONT)),('theme_override_font_sizes/font_size',str(max(9,round(14*k2)))),('text','"%s"'%text),('vertical_alignment','1'),('mouse_filter','2')]
    if center: props.insert(-2,('horizontal_alignment','1'))
    node('Label_'+key,'Label','UI/Root/HUD',props)
label('lv','LV  1',205,136,100); label('xp','XP  0/100',470,136,120); label('coins','COINS  0',795,136,110)
label('potions','POTIONS  3',1075,136,130); label('soul','SOUL  100',1405,136,110); label('hp','HP  100/100',945,262,97,True)
# --- dialogue box (ornate frame + text)
dk=DLG_W/926.0; ph=309*dk
node('DialoguePanel','ColorRect','UI/Root',rect((960-DLG_W)/2,128,DLG_W,ph)+[('color','Color(0, 0, 0, 0)')])
node('Frame','TextureRect','UI/Root/DialoguePanel',rect(0,0,DLG_W,ph)+[('mouse_filter','2'),('texture',X('Texture2D','res://assets/ui/dialogue_frame.png')),('expand_mode','1'),('stretch_mode','0'),('texture_filter','2')])
node('Text','Label','UI/Root/DialoguePanel',rect(138*dk+8,91*dk+4,670*dk-16,164*dk-8)+[('theme_override_colors/font_color','Color(0.86, 0.87, 0.98, 1)'),('theme_override_colors/font_outline_color','Color(0.02, 0, 0.06, 0.95)'),('theme_override_constants/line_spacing','3'),('theme_override_constants/outline_size','3'),('theme_override_fonts/font',X('FontFile',HUD_FONT)),('theme_override_font_sizes/font_size','13'),('text','"You awaken among the forgotten. Find the crypt key and follow the blue flame.\\n\\n[ E / click ] Continue"'),('autowrap_mode','3'),('clip_text','true'),('mouse_filter','2')])

out='[gd_scene load_steps=%d format=3]\n\n'%(len(ext)+len(sub)+1)
for t,p,i in ext: out+='[ext_resource type="%s" path="%s" id="%d"]\n'%(t,p,i)
out+='\n'+'\n'.join(sub)+'\n'+'\n'.join(nodes)
open(os.path.join(ROOT,'scenes','main.tscn'),'w').write(out)
print('wrote scenes/main.tscn:',len(nodes),'nodes')
