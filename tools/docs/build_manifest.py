"""Writes docs/ASSET_MANIFEST.csv: every asset, its size, what the REPO shows about how it was made, and the
columns the team must fill in (author / tool / licence). Run from the project folder."""
import os,csv,hashlib
from PIL import Image
R=os.path.join(os.path.dirname(__file__),'..','..')
def how(p):
    if p.startswith('assets/sprites/') and p.endswith('_sheet.png'):
        return 'game sprite sheet; frames cut/assembled by tools/new_sheet/build_*_from_sheet.py from assets/reference/*_sheet*.png, then 2x-scaled by tools/sprite_upscale/upscale.py','Aseprite / Krita / GIMP (grid = fw x fh in scripts/sprite_defs.gd)'
    if p.startswith('assets/reference/'): return 'reference character sheet used as the SOURCE of the sprite sheets (origin not recorded in the repo)','Aseprite / Krita / GIMP'
    if p.startswith('assets/backgrounds/'): return 'area background; origin not recorded in the repo (ASSET_LICENSES.txt says: supplied by the team)','Krita / GIMP / Photoshop (keep 1800x540)'
    if p.startswith('assets/ui/'): return 'UI art; cut from a team mockup / built by tools/hud and tools/loading_screen','Krita / GIMP / Aseprite'
    if p.startswith('assets/tiles/'): return 'tile sheet; origin not recorded in the repo','Aseprite / Tiled'
    if p.startswith('assets/audio/'): return 'WAV effect/ambience; no generator script in the repo, origin not recorded','Audacity / LMMS / Reaper'
    if p.startswith('assets/fonts/'): return 'DejaVu Serif Condensed Bold (third-party font, free licence)','FontForge'
    if p.startswith('scripts/') or p.startswith('tools/'): return 'source code','Godot script editor / any text editor'
    if p.startswith('scenes/'): return 'Godot scene (text)','Godot editor'
    return 'other',''
rows=[]
for d,_,fs in os.walk(R):
    for fn in fs:
        full=os.path.join(d,fn); p=os.path.relpath(full,R).replace(os.sep,'/')
        if p.startswith('docs/') or fn.endswith('.import') or '/old_' in p or p.endswith('.bak') or '/lowres_original/' in p: continue
        if not p.split('.')[-1] in ('png','wav','ttf','gd','tscn','py'): continue
        dim=''
        if p.endswith('.png'):
            try: dim='%dx%d'%Image.open(full).size
            except Exception: pass
        h,e=how(p)
        rows.append([p,dim,os.path.getsize(full),hashlib.sha256(open(full,'rb').read()).hexdigest()[:12],h,e,'','','',''])
rows.sort()
with open(os.path.join(R,'docs','ASSET_MANIFEST.csv'),'w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['file','pixels','bytes','sha256_12','what the repo shows','edit with','AUTHOR (team fills)','TOOL used (team fills)','LICENCE / permission (team fills)','what the team changed by hand (team fills)']); w.writerows(rows)
print(len(rows),'rows')
