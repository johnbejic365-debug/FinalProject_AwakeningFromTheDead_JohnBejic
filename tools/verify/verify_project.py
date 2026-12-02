"""Static checks for the Godot project (no Godot needed).  Run from the project folder:
    python3 tools/verify/verify_project.py
Checks: duplicate functions, tabs/space mixing, missing res:// files, scene nodes that scripts expect,
background sizes, HUD/dialogue assets. Exit code 0 = all checks passed."""
import re, os, sys, glob
from PIL import Image
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')
os.chdir(ROOT)
ok=True
def check(name,cond,detail=''):
    global ok
    print(('PASS  ' if cond else 'FAIL  ')+name+(('  -> '+detail) if detail else ''))
    ok&=bool(cond)

gd=[f for f in glob.glob('scripts/*.gd')]
for f in sorted(gd):
    src=open(f,encoding='utf8').read()
    funcs=re.findall(r'^func\s+(\w+)',src,re.M)
    dup=sorted({x for x in funcs if funcs.count(x)>1})
    check('no duplicate functions: '+f,not dup,', '.join(dup))
    lines=[l for l in src.split('\n') if l.strip()]
    tab=any(l.startswith('\t') for l in lines); sp=any(l.startswith('    ') for l in lines)
    check('consistent indentation (tabs OR spaces): '+f,not(tab and sp))

# every res:// path used by scripts and scenes exists
missing=set()
for f in gd+glob.glob('scenes/*.tscn')+glob.glob('scenes/characters/*.tscn'):
    for m in re.findall(r'res://[\w/\-\.\u00f1 ]+\.\w+',open(f,encoding='utf8').read()):
        if not os.path.exists(m.replace('res://','')): missing.add((f,m))
check('all res:// files referenced exist',not missing,str(sorted(missing)))

# scene nodes main.gd expects
tscn=open('scenes/main.tscn',encoding='utf8').read()
paths=set()
for m in re.finditer(r'\[node name="([^"]+)" type="[^"]+"(?: parent="([^"]+)")?',tscn):
    n,p=m.groups(); paths.add(n if p is None else (n if p=='.' else p+'/'+n))
root=[m.group(1) for m in re.finditer(r'\[node name="([^"]+)" type="[^"]+"\]',tscn)][0]
paths={p for p in paths if p!=root}
need=['TitleBackground','World/Background','World/Ground','World/Ground/CollisionShape2D','World/PlayerStart','UI/Root','UI/Root/HUD',
      'UI/Root/HUD/HealthBar','UI/Root/HUD/HealthBar/HPFill','UI/Root/DialoguePanel','UI/Root/DialoguePanel/Text']
need+=['UI/Root/HUD/Label_'+k for k in ['lv','xp','coins','potions','soul','hp']]
for n in need: check('main.tscn has node '+n,n in paths)
main=open('scripts/main.gd',encoding='utf8').read()
for n in ['World/Background','World/Ground','World/PlayerStart','TitleBackground','DialoguePanel','HealthBar','HPFill']:
    check('main.gd looks up "%s"'%n,n in main)


# ---- v60: per-area markers in main.tscn
import json
enemy_src=open('scripts/enemy.gd',encoding='utf8').read()
kinds=set(re.findall(r'^\s+"([A-Za-z ]+)": \{"sheet"',enemy_src,re.M))
def children(prefix): return sorted(q[len(prefix):] for q in paths if q.startswith(prefix) and '/' not in q[len(prefix):])
for i in range(6):
    ap='World/Areas/Area%d'%i
    check('area %d node exists'%i,ap in paths)
    ens=children(ap+'/Enemies/')
    check('area %d has %d enemy markers'%(i,6+i),len(ens)==6+i,str(len(ens)))
    check('area %d has Exit marker'%i,ap+'/Exit' in paths)
bad=[k for k in re.findall(r'metadata/kind = "([^"]+)"',tscn) if k not in kinds]
check('every enemy marker kind exists in enemy.gd KINDS',not bad,str(bad))
check('Grave King boss marker in area 5','World/Areas/Area5/Boss' in paths)
npc_names=re.findall(r'metadata/display_name = "([^"]+)"',tscn)
check('9 NPC/interactable markers (Echo, Guard, Lysa, Nino, Marlock, Miles, Shrine, Record, Key)',len(npc_names)==9,str(npc_names))
mem=len([p for p in paths if re.match(r'World/Areas/Area\d/Memories/Memory\d+$',p)])
check('8 memory markers (= the 8 fragments counted in the HUD)',mem==8,str(mem))
check('main.gd reads the area markers','_area_group(' in main and 'World/Areas' in main and 'exit_x' in main)
check('every NPC marker has dialogue text',len(re.findall(r'metadata/text = "[^"]+"',tscn))==9)
# brace/paren balance of the GDScript we touched
for f in ['scripts/main.gd']:
    t=re.sub(r'"(?:[^"\\\n]|\\.)*"','""',open(f,encoding='utf8').read()); t=re.sub(r'#.*','',t)
    check('brackets balanced in '+f,all(t.count(a)==t.count(b) for a,b in ['()','[]','{}']))

# ---- v61: character scenes (SpriteFrames) + area backgrounds
_sd=open('scripts/sprite_defs.gd',encoding='utf8').read()
SH=json.loads(_sd[_sd.index('const SHEETS := ')+16:_sd.rindex('}')+1])
for sid,sh in SH.items():
    fp='scenes/characters/%s.tscn'%sid
    if not os.path.exists(fp): check('character scene '+sid,False,'missing'); continue
    t=open(fp,encoding='utf8').read()
    regs=[tuple(map(int,m)) for m in re.findall(r'region = Rect2\((\d+), (\d+), (\d+), (\d+)\)',t)]
    W,H=Image.open(sh['path'].replace('res://','')).size
    inside=all(x+w<=W and y+h<=H for x,y,w,h in regs)
    want=sum(int(a['n']) for a in sh['anims'].values())
    check('character scene %s: %d frames inside the sheet'%(sid,want),inside and len(regs)==want,'%d regions'%len(regs))
    check('character scene %s has AnimatedSprite2D "Animated"'%sid,'name="Animated" type="AnimatedSprite2D"' in t)
for i in range(6):
    check('area %d has Background node'%i,'World/Areas/Area%d/Background'%i in paths)
    check('area %d is visible in the editor'%i,('[node name="Area%d" type="Node2D" parent="World/Areas"]\nposition = Vector2(0, %d)\nmetadata'%(i,i*640)) in tscn)
    check('area %d has GroundLine + title'%i,'World/Areas/Area%d/GroundLine'%i in paths and 'World/Areas/Area%d/AreaTitle'%i in paths)
check('anim_sprite.gd reads character scenes','_sheet_from_scene' in open('scripts/anim_sprite.gd',encoding='utf8').read())
a_s=open('scripts/anim_sprite.gd',encoding='utf8').read()
t2=re.sub(r'"(?:[^"\\\n]|\\.)*"','""',a_s); t2=re.sub(r'#.*','',t2)
check('brackets balanced in anim_sprite.gd',all(t2.count(a)==t2.count(b) for a,b in ['()','[]','{}']))

# art sizes
for f in ['forgotten_graveyard','abandoned_village','dark_forest','underground_cave','cursed_castle','final_arena']:
    sz=Image.open('assets/backgrounds/%s.png'%f).size
    check('background %s is 1800x540'%f,sz==(1800,540),str(sz))
check('dialogue frame has transparency',Image.open('assets/ui/dialogue_frame.png').mode=='RGBA')
print('\nRESULT:','ALL CHECKS PASSED' if ok else 'SOME CHECKS FAILED')
sys.exit(0 if ok else 1)
