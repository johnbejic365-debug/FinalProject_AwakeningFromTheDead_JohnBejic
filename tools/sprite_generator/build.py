import sys, os, json, math
sys.path.insert(0, os.path.dirname(__file__))
from figure import *
import specs as S
import anims as A

OUTDIR = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/out_sprites'
os.makedirs(OUTDIR, exist_ok=True)

FW, FH, CX, GY = 144, 104, 72, 92         # humanoid frame (wide: spears, staffs and swings reach forward)
BW, BH, BCX, BGY = 192, 140, 96, 120      # boss frame
SW, SH_, SCX, SGY = 96, 56, 48, 52        # slime frame


def render_pose(spec, pose, W, H, cx, gy):
    pose = dict(pose)
    if pose.get('fx') and any(f[0] == 'orb' for f in pose['fx']):
        pose['fx_pulse'] = 1
    f = Fig(spec, pose, W, H, cx, gy)
    img = f.render()
    s = f.s
    for fx in pose.get('fx') or []:
        if fx[0] == 'hand_orb':
            glow_fx(img, (f.j['hN'][0] + 1.5, f.j['hN'][1]), fx[2], fx[1], 0.75)
        elif fx[0] == 'tip_glow' and f.orb_pos is not None:
            glow_fx(img, f.orb_pos, fx[2], fx[1], 0.7)
        if fx[0] == 'arc':
            _, a0, a1, rin, rout, col, al = fx
            arc_fx(img, f.j['sh'], rin * s, rout * s, a0, a1, col, al)
    if pose.get('ghosts'):
        base = Image.new('RGBA', img.size, (0, 0, 0, 0))
        arr = np.array(img).astype(np.float32)
        tint = arr.copy()
        tint[..., :3] = tint[..., :3] * 0.3 + np.array([110, 220, 255]) * 0.7
        for k in range(1, pose['ghosts'] + 1):
            t = tint.copy()
            t[..., 3] *= 0.34 / k
            g = Image.fromarray(t.astype(np.uint8), 'RGBA')
            base.alpha_composite(g, (-9 * k, 0))
        base.alpha_composite(img)
        img = base
    if pose.get('alpha') is not None:
        arr = np.array(img).astype(np.float32)
        arr[..., 3] *= pose['alpha']
        img = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    return img


# ------------------------------------------------------------------ slime
def slime_frame(pose, W=SW, H=SH_, cx=SCX, gy=SGY):
    cv = Canvas(W, H)
    w, h, lean, dx, lift = pose.get('w', 30), pose.get('h', 24), pose.get('lean', 0), pose.get('dx', 0), pose.get('lift', 0)
    base = gy - lift
    pts = []
    for k in range(48):
        t = 2 * math.pi * k / 48
        x = math.cos(t) * w / 2
        yy = math.sin(t)
        y = min(base, (base - h * 0.5) + yy * h * 0.5 * (1.0 if yy < 0 else 1.25))
        pts.append((cx + dx + x + lean * ((base - y) / max(h, 1)) * 3, y))
    body = (72, 184, 84)
    m = cv.mk().poly(pts).get()
    cv.paint(m, body, grp='body', shade=3, hi=2, alpha=0.93, hcol=(150, 236, 140), scol=(30, 112, 66))
    # inner lighter blob
    ix, iy = cx + dx - w * 0.14, base - h * 0.62
    cv.paint(cv.mk().ell(ix, iy, w * 0.22, h * 0.2).get() & m, (122, 214, 112), grp='in', shade=0, hi=0, line=False, alpha=0.9)
    # nucleus
    nx, ny = cx + dx + w * 0.05 + lean, base - h * 0.32
    cv.paint(cv.mk().ell(nx, ny, w * 0.11, h * 0.13).get() & m, (40, 140, 76), grp='nuc', shade=1, hi=0, line=False, alpha=1.0)
    # highlights
    for q in [(ix - 2, iy - 2), (ix - 1, iy - 3), (ix + 1, iy - 3)]:
        cv.px(q[0], q[1], (236, 255, 232))
    # eyes
    if not pose.get('closed'):
        ey = base - h * 0.62
        for ox in (w * 0.16, w * 0.36):
            ex = cx + dx + ox + lean
            cv.paint(cv.mk().ell(ex, ey, 2.4, 2.9).get() & m, (16, 22, 30), grp='eye%d' % int(ox), shade=0, hi=0, line=False)
            cv.px(ex - 0.6, ey - 1.0, (240, 255, 240))
            cv.px(ex - 0.6, ey - 0.0, (200, 240, 210))
    else:
        ey = base - h * 0.6
        for ox in (w * 0.16, w * 0.36):
            ex = cx + dx + ox + lean
            cv.pxs([(ex - 1, ey), (ex, ey + 1), (ex + 1, ey)], (20, 40, 60))
    if pose.get('mouth'):
        mx, my = cx + dx + w * 0.28 + lean, base - h * 0.3
        cv.paint(cv.mk().ell(mx, my, 3.0, 2.2).get() & m, (16, 60, 40), grp='mouth', shade=0, hi=0, line=False)
    for (ox, oy, r) in pose.get('drops', []):
        cv.paint(cv.mk().ell(cx + ox, base - oy, r).get(), body, grp='drop%d' % int(ox), shade=1, hi=1, alpha=0.93, hcol=(150, 236, 140), scol=(30, 112, 66))
    cv.outline(col=(10, 36, 28), ghost=True)
    return cv.image()


def slime_frames():
    out = {}
    out['idle'] = [dict(w=30 - 2 * s, h=24 + 2 * s) for s in [math.sin(2 * math.pi * i / 4) for i in range(4)]]
    mv = [dict(w=34, h=17, dx=0), dict(w=26, h=30, lift=4, dx=2), dict(w=24, h=32, lift=10, dx=5), dict(w=26, h=30, lift=6, dx=7),
          dict(w=36, h=15, dx=8, lift=0), dict(w=31, h=23, dx=2)]
    out['move'] = mv
    out['attack'] = [dict(w=34, h=17, lean=-3, dx=-2), dict(w=26, h=32, lean=-5, dx=-3), dict(w=40, h=18, lean=6, dx=8, mouth=True),
                     dict(w=44, h=16, lean=7, dx=11, mouth=True), dict(w=32, h=22, dx=3)]
    out['hurt'] = [dict(w=38, h=14, closed=True, dx=-3), dict(w=33, h=20, closed=True, dx=-2)]
    out['death'] = [dict(w=36, h=14, closed=True), dict(w=40, h=11, closed=True, drops=[(-14, 4, 2)]),
                    dict(w=44, h=8, closed=True, drops=[(-18, 3, 2), (16, 3, 1.6)]), dict(w=46, h=5, closed=True, drops=[(-20, 2, 1.6), (18, 2, 1.4)]),
                    dict(w=46, h=4, closed=True, drops=[(-20, 2, 1.2)])]
    return out


# ------------------------------------------------------------------ sheets
def assemble(rows, cols, fw, fh, rendered):
    sheet = Image.new('RGBA', (cols * fw, len(rows) * fh), (0, 0, 0, 0))
    for r, (name, frames) in enumerate(rendered):
        for c, im in enumerate(frames):
            sheet.alpha_composite(im, (c * fw, r * fh))
    return sheet


DEFS = {}


def add_def(sid, rows, cols, fw, fh, cx, gy, fps, loops):
    anims = {}
    for r, (name, frames) in enumerate(rows):
        anims[name] = dict(row=r, n=len(frames), fps=fps.get(name, 10), loop=name in loops)
    DEFS[sid] = dict(path='res://assets/sprites/%s_sheet.png' % sid, fw=fw, fh=fh, cols=cols, rows=len(rows), cx=cx, gy=gy, scale=1.7, anims=anims)


def humanoid_sheet(sid, spec, anim_rows, cols=6, fw=FW, fh=FH, cx=CX, gy=GY, fps=None, fade=False):
    rendered = []
    for name, poses in anim_rows:
        frames = [render_pose(spec, p, fw, fh, cx, gy) for p in poses]
        rendered.append((name, frames))
    sheet = assemble(anim_rows, cols, fw, fh, rendered)
    sheet.save(os.path.join(OUTDIR, sid + '_sheet.png'))
    add_def(sid, rendered, cols, fw, fh, cx, gy, fps or dict(idle=6, walk=10, attack=14, hurt=8, death=7, talk=8, run=14, heavy=11, jump=8, dash=16),
            loops={'idle', 'walk', 'run'})
    return rendered


def std_rows(attack, walkamp=24, idle_arms=None, walk_arms=None, death_fade=False, walk_kw=None, idle_kw=None, talk=False):
    rows = [('idle', A.idle(4, arms=idle_arms, **(idle_kw or {}))),
            ('walk', A.walk(6, amp=walkamp, arms=walk_arms, **(walk_kw or {}))),
            ('attack' if not talk else 'talk', attack),
            ('hurt', A.hurt()), ('death', A.death(5, fade=death_fade))]
    return rows


def build_player():
    sp = S.UNDEAD_WARRIOR
    rows = [('idle', A.idle(6)), ('run', A.walk(8, amp=40, run=True, torso=12)),
            ('attack', A.attack_light()), ('heavy', A.attack_heavy()), ('jump', A.jump()), ('dash', A.dash()),
            ('hurt', A.hurt()), ('death', A.death(7))]
    # player idle: weapon at rest, slightly different breathing
    humanoid_sheet('undead_warrior', sp, rows, 8)


def build_enemies():
    C = 8
    def rows(idle, walk, attack, hurt=None, heavy=None, death_fade=False, drop=False):
        r = [('idle', idle), ('walk', walk), ('attack', attack)]
        if heavy: r.append(('heavy', heavy))
        r += [('hurt', hurt or A.hurt()), ('death', A.death(5, fade=death_fade, drop_weapon=drop))]
        return r
    skel_walk = A.walk(8, amp=22, torso=7)
    humanoid_sheet('skeleton', S.SKELETON, rows(A.idle(6), skel_walk, A.attack_light((236, 226, 214))), C,
                   fps=dict(idle=6, walk=11, attack=12, hurt=8, death=7))
    humanoid_sheet('zombie', S.ZOMBIE, rows(A.idle(6, arms=dict(aN=(78, 8), aF=(72, 12)), torso=6),
                   A.walk(8, amp=14, torso=8, arm_base=76, arm_amp=9), A.attack_smash()), C,
                   fps=dict(idle=5, walk=7, attack=9, hurt=8, death=6))
    humanoid_sheet('ghoul', S.GHOUL, rows(A.idle(6, arms=dict(aN=(30, 24), aF=(22, 30))),
                   A.walk(8, amp=38, torso=10, arm_base=28, arm_amp=34, wind=0.5), A.attack_pounce()), C,
                   fps=dict(idle=7, walk=15, attack=12, hurt=8, death=7))
    humanoid_sheet('bone_archer', S.BONE_ARCHER, rows(A.idle(6, arms=dict(aN=(30, 40), aF=(10, 40))),
                   A.walk(8, amp=20, torso=5, arm_base=26, arm_amp=6), A.attack_bow()), C,
                   fps=dict(idle=6, walk=10, attack=8, hurt=8, death=7))
    humanoid_sheet('wraith', S.WRAITH, rows(A.idle_float(6), A.walk_float(8), A.attack_wraith2(), A.hurt_float(), death_fade=True), C,
                   fps=dict(idle=6, walk=9, attack=9, hurt=8, death=6))
    humanoid_sheet('undead_knight', S.UNDEAD_KNIGHT, rows(A.idle(6), A.walk(8, amp=18, torso=4), A.attack_poke(), drop=True), C,
                   fps=dict(idle=5, walk=8, attack=9, hurt=8, death=6))
    humanoid_sheet('necromancer', S.NECROMANCER, rows(A.idle(6), A.walk(8, amp=12, torso=3), A.attack_cast2(), drop=True), C,
                   fps=dict(idle=6, walk=8, attack=8, hurt=8, death=6))
    humanoid_sheet('grave_king', S.GRAVE_KING, rows(A.idle(6, arms=dict(aN=(52, 40), aF=(34, 40))), A.walk(8, amp=20, torso=4, arms=dict(aN=(52, 40), aF=(34, 40))), A.attack_light((255, 120, 140)), heavy=A.attack_heavy((255, 90, 110)), drop=True), C,
                   BW, BH, BCX, BGY, fps=dict(idle=5, walk=8, attack=11, heavy=9, hurt=8, death=5))
    # slime
    sf = slime_frames()
    rows_ = [(k, [slime_frame(p) for p in sf[k]]) for k in ['idle', 'move', 'attack', 'hurt', 'death']]
    sheet = assemble(rows_, 6, SW, SH_, rows_)
    sheet.save(os.path.join(OUTDIR, 'slime_sheet.png'))
    add_def('slime', rows_, 6, SW, SH_, SCX, SGY, dict(idle=5, move=9, attack=10, hurt=8, death=6), loops={'idle', 'move'})


def build_npcs():
    nrow = lambda: A.gesture(6)
    def rows_for(arms=None, idle_kw=None):
        return [('idle', A.idle(4, arms=arms, **(idle_kw or {}))), ('walk', A.walk(6, amp=18)), ('talk', nrow()),
                ('hurt', A.hurt()), ('death', A.death(5))]
    humanoid_sheet('village_guard', S.VILLAGE_GUARD, rows_for(), 6)
    humanoid_sheet('lysa', S.LYSA, rows_for(), 6)
    humanoid_sheet('nino', S.NINO, rows_for(), 6)
    humanoid_sheet('elder_marlock', S.ELDER_MARLOCK, rows_for(), 6)
    humanoid_sheet('miles', S.MILES, rows_for(), 6)


if __name__ == '__main__':
    which = 'enemies'   # only enemies are generated; player + NPCs come from tools/reference_sheet
    build_enemies()
    json.dump(DEFS, open(os.path.join(OUTDIR, '_defs_%s.json' % which), 'w'), indent=1)
    print('built', which, list(DEFS))
