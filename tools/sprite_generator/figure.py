import math
from pxlib import *

POSE_DEFAULT = dict(hx=0, lift=0, torso=0, head=0, lN=(6, -8), lF=(-6, -4), aN=(8, 24), aF=(-10, 28),
                    wa=None, two=False, sway=0, bob=0, wind=0, draw=0, fx=None, crouch=0, rotfx=0, ghosts=0)


def P(**k):
    d = dict(POSE_DEFAULT)
    d.update(k)
    return d


def ik(S, T, L1, L2):
    dx, dy = T[0] - S[0], T[1] - S[1]
    D = math.hypot(dx, dy)
    D = max(0.01, min(D, L1 + L2 - 0.02))
    a = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
    h = math.sqrt(max(L1 * L1 - a * a, 0))
    ux, uy = dx / math.hypot(dx, dy or 1e-6) if (dx or dy) else 0, dy / math.hypot(dx or 1e-6, dy) if (dx or dy) else 1
    L = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / L, dy / L
    px, py = S[0] + ux * a, S[1] + uy * a
    c1 = (px - uy * h, py + ux * h)
    c2 = (px + uy * h, py - ux * h)
    return c1 if c1[1] > c2[1] else c2


class Fig:
    def __init__(self, spec, pose, W, H, cx, gy):
        self.sp, self.p, self.W, self.H, self.cx, self.gy = spec, pose, W, H, cx, gy
        self.cv = Canvas(W, H)
        self.fxl = []     # (kind, args) drawn after outline
        self.orb_pos = None
        self.s = spec.get('s', 1.0)
        self.j = self.solve()

    # ------------------------------------------------------------------ rig
    def solve(self):
        sp, p, s = self.sp, self.p, self.s
        legk = sp.get('leg', 1.0)
        Lth, Lsh = 9.2 * s * legk, 9.0 * s * legk
        Lt = 13.2 * s * sp.get('torsoL', 1.0)
        Lu, Lf = 7.0 * s * sp.get('arm', 1.0), 6.8 * s * sp.get('arm', 1.0)
        foot_h = 3.0 * s
        j = {}

        def leg(a, b):
            k = dv(a, Lth)
            return k, add(k, dv(a + b, Lsh))
        kN, anN = leg(*p['lN'])
        kF, anF = leg(*p['lF'])
        if sp.get('hover') is not None:
            hip = (self.cx + p['hx'] * s, self.gy - sp['hover'] * s - p['lift'] * s)
        else:
            low = max(anN[1], anF[1]) + foot_h
            hip = (self.cx + p['hx'] * s, self.gy - low - p['lift'] * s)
        j['hip'] = hip
        j['kN'], j['anN'] = add(hip, kN), add(hip, anN)
        j['kF'], j['anF'] = add(hip, kF), add(hip, anF)
        j['sN'] = p['lN'][0] + p['lN'][1]
        j['sF'] = p['lF'][0] + p['lF'][1]
        tor = p['torso'] + sp.get('hunch', 0)
        j['tor'] = tor
        neck = add(hip, uv(tor, Lt))
        neck = (neck[0], neck[1] - p['bob'])
        j['neck'] = neck
        perp = (math.cos(rad(tor)), math.sin(rad(tor)))
        j['perp'] = perp
        sh = add(add(hip, uv(tor, Lt * 0.9)), mul(perp, 0.2))
        sh = (sh[0], sh[1] - p['bob'])
        j['sh'] = sh
        ha = tor + p['head']
        j['ha'] = ha
        hs = sp.get('hs', 0.92) * s
        j['hs'] = hs
        j['C'] = add(neck, uv(ha, 5.4 * hs + 0.3 * s))
        shN, shF = add(sh, mul(perp, 0.8 * s)), add(sh, mul(perp, -0.8 * s))
        j['shN'], j['shF'] = shN, shF
        uN, bN = p['aN']
        uF, bF = p['aF']
        j['eN'] = add(shN, dv(uN, Lu))
        j['hN'] = add(j['eN'], dv(uN + bN, Lf))
        wa = p['wa'] if p['wa'] is not None else sp.get('w_idle', 55)
        j['wa'] = wa
        w = sp.get('weapon')
        if p['two'] and w:
            d = uv(wa, 1)
            if w['t'] == 'bow':
                tgt = (j['hN'][0] - 1.0 * s - p['draw'] * 8 * s, j['hN'][1] + 0.5)
            else:
                tgt = sub(j['hN'], mul(d, 3.8 * s))
            j['hF'] = tgt
            j['eF'] = ik(shF, tgt, Lu, Lf)
        else:
            j['eF'] = add(shF, dv(uF, Lu))
            j['hF'] = add(j['eF'], dv(uF + bF, Lf))
        j['Lu'], j['Lf'] = Lu, Lf
        return j

    def tp(self, u, v):
        j = self.j
        Lt = 13.2 * self.s * self.sp.get('torsoL', 1.0)
        base = add(j['hip'], uv(j['tor'], Lt * u))
        return add(base, mul(j['perp'], v * self.s * self.sp.get('build', 1.0)))

    def hp(self, dx, dy):
        """head-local offset -> world point."""
        j = self.j
        r = rot((dx * j['hs'], dy * j['hs']), j['ha'])
        return add(j['C'], r)

    # ---------------------------------------------------------------- parts
    def skin(self, far=False):
        c = self.sp['skin']
        return dark(c, 0.3) if far else c

    def limb_col(self, base, far):
        return dark(base, 0.3) if far else base

    def draw_leg(self, far):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        lw = sp.get('limb', 1.0)
        hip = add(j['hip'], (-0.7 * s if far else 0.7 * s, 0))
        k = j['kF'] if far else j['kN']
        an = j['anF'] if far else j['anN']
        sa = j['sF'] if far else j['sN']
        pants = sp['pants']
        pc = self.limb_col(pants, far)
        bc = self.limb_col(sp['boots'], far)
        g = 'legF' if far else 'legN'
        m = cv.mk().cap(hip, 3.1 * s * lw, k, 2.3 * s * lw)
        cv.paint(m.get(), pc, grp=g + 'a', shade=2, hi=1)
        bh = sp.get('boot_h', 0.45)
        sp0 = lerp2(k, an, 1 - bh) if bh > 0 else an
        if sp.get('bare_shin'):
            m = cv.mk().cap(k, 2.3 * s * lw, an, 1.7 * s * lw)
            cv.paint(m.get(), self.limb_col(sp.get('shin_col', pants), far), grp=g + 'b')
            if bh > 0:
                m = cv.mk().cap(sp0, 2.0 * s * lw, an, 1.8 * s * lw)
                cv.paint(m.get(), bc, grp=g + 'b')
        else:
            m = cv.mk().cap(k, 2.3 * s * lw, an, 1.7 * s * lw)
            cv.paint(m.get(), pc, grp=g + 'b')
            if bh > 0:
                m = cv.mk().cap(sp0, 2.1 * s * lw, an, 1.9 * s * lw)
                cv.paint(m.get(), bc, grp=g + 'b')
        if sp.get('knee'):
            m = cv.mk().ell(k[0] + 0.4, k[1], 2.0 * s * lw)
            cv.paint(m.get(), self.limb_col(sp['knee'], far), grp=g + 'a', shade=1, hi=1)
        # foot
        flat = abs(an[1] + 3.0 * s - self.gy) < 1.0
        th = 0 if flat else max(-35, min(35, -0.45 * sa))
        heel = add(an, rot((-2.0 * s, 1.1 * s), th))
        toe = add(an, rot((3.7 * s * sp.get('foot', 1.0), 1.5 * s), th))
        m = cv.mk().cap(heel, 1.8 * s * lw, toe, 1.5 * s * lw)
        cv.paint(m.get(), bc if not sp.get('bare_foot') else self.limb_col(self.sp['skin'], far), grp=g + 'b', shade=1, hi=1)
        if sp.get('claws') and not far:
            for i in range(3):
                cv.px(toe[0] + 1.6 + i * 0.0, toe[1] - 0.6 + i * 0.9, (220, 214, 190))

    def draw_arm(self, far):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        lw = sp.get('limb', 1.0)
        shd = j['shF'] if far else j['shN']
        e = j['eF'] if far else j['eN']
        h = j['hF'] if far else j['hN']
        slv = sp.get('sleeve')
        slvf = sp.get('sleeve_f')
        skin = self.skin(far)
        uc = self.limb_col(slv, far) if slv else skin
        fc = self.limb_col(slvf, far) if slvf else skin
        g = 'armF' if far else 'armN'
        m = cv.mk().cap(shd, 2.5 * s * lw, e, 1.9 * s * lw)
        cv.paint(m.get(), uc, grp=g + 'a', shade=2, hi=1)
        m = cv.mk().cap(e, 1.9 * s * lw, h, 1.5 * s * lw)
        cv.paint(m.get(), fc, grp=g + 'b', shade=1, hi=1)
        if sp.get('bracer') and not far:
            m = cv.mk().cap(lerp2(e, h, 0.35), 2.0 * s * lw, lerp2(e, h, 0.8), 1.8 * s * lw)
            cv.paint(m.get(), sp['bracer'], grp=g + 'b', shade=1, hi=1)
        gl = self.limb_col(sp['glove'], far) if sp.get('glove') else skin
        m = cv.mk().ell(h[0], h[1], 1.7 * s * lw)
        cv.paint(m.get(), gl, grp=g + 'c', shade=1, hi=1, line=True)
        if sp.get('claws'):
            d = sub(h, e)
            L = math.hypot(*d) or 1
            d = (d[0] / L, d[1] / L)
            for off in (-0.9, 0, 0.9):
                a = add(h, (d[0] * 1.2 - d[1] * off, d[1] * 1.2 + d[0] * off))
                b = add(h, (d[0] * 3.6 - d[1] * off * 1.4, d[1] * 3.6 + d[0] * off * 1.4))
                m = cv.mk().cap(a, 0.5, b, 0.15)
                cv.paint(m.get(), (226, 220, 196), shade=0, hi=0, line=False, grp=g + 'c')

    def draw_torso(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        b = sp.get('build', 1.0)
        prof = sp.get('prof', [(0, -3.4, 3.5), (0.3, -3.2, 3.2), (0.65, -4.2, 4.7), (0.92, -3.9, 4.0), (1.0, -2.4, 2.6)])
        back = [self.tp(u, vb) for u, vb, vf in prof]
        front = [self.tp(u, vf) for u, vb, vf in prof][::-1]
        mask = cv.mk().poly(back + front)
        sh = j['shN']
        mask.ell(sh[0] - 0.6, sh[1] + 0.5, 3.2 * s * b)
        m = mask.get()
        st = sp.get('tstyle', 'tunic')
        tcol = sp['torso']
        if st == 'bare':
            tcol = sp['skin']
        cv.paint(m, tcol, grp='torso', shade=2, hi=1)
        self.torso_m = m
        # lower tunic / skirt
        if sp.get('skirt'):
            sl = sp['skirt'] * s
            pts = [self.tp(0.12, -3.6), self.tp(0.12, 3.8), add(self.tp(-0.05, 4.9), (1.2, sl)), add(self.tp(-0.05, -4.9), (-1.2, sl))]
            if sp.get('tatter'):
                pts = [self.tp(0.12, -3.6), self.tp(0.12, 3.8)]
                for i in range(6, -1, -1):
                    x = -5.2 + i * 1.75
                    pts.append(add(j['hip'], (x * s + 0.8, sl * (0.8 + 0.5 * (i % 2)) + 1)))
            cv.paint(cv.mk().poly(pts).get(), sp.get('skirt_col', tcol), grp='torso2', shade=2, hi=0)
        if st == 'ribs':
            for i in range(4):
                u = 0.42 + i * 0.12
                a = self.tp(u, -1.6)
                c = self.tp(u + 0.01, 3.4)
                for t in range(7):
                    q = lerp2(a, c, t / 6)
                    cv.px(q[0], q[1] + math.sin(t / 6 * math.pi) * 0.9, (112, 70, 72))
            for t in range(9):
                q = self.tp(0.1 + t * 0.1, -0.2)
                cv.px(q[0], q[1], (112, 70, 72))
        if st == 'bare':
            for q in [self.tp(0.62, 1.4), self.tp(0.62, 3.0), self.tp(0.46, 1.8), self.tp(0.46, 3.2), self.tp(0.3, 2.0)]:
                cv.px(q[0], q[1], dark(sp['skin'], 0.35))
            q = self.tp(0.52, 0.2)
            cv.px(q[0], q[1], dark(sp['skin'], 0.3))
        if sp.get('plate'):
            f = [self.tp(0.3, 0.2), self.tp(0.96, 0.2), self.tp(0.96, 4.4), self.tp(0.62, 5.2), self.tp(0.3, 3.8)]
            pm = cv.mk().poly(f).get() & m
            cv.paint(pm, sp['plate'], grp='plate', shade=2, hi=1)
            q = self.tp(0.8, 3.2)
            cv.px(q[0], q[1], lite(sp['plate'], 0.55))
            for i in range(3):
                q = self.tp(0.42 + i * 0.1, 1.0 + i * 0.4)
                cv.px(q[0], q[1], dark(sp['plate'], 0.5))
        if sp.get('vest'):
            f = [self.tp(0.1, 1.2), self.tp(0.95, 1.8), self.tp(0.95, 4.2), self.tp(0.6, 5.0), self.tp(0.1, 3.9)]
            vm = cv.mk().poly(f).get() & m
            cv.paint(vm, sp['vest'], grp='vest', shade=2, hi=1)
        if sp.get('sash'):
            f = [self.tp(0.95, -2.8), self.tp(0.95, 0.8), self.tp(0.08, 4.6), self.tp(0.08, 1.2)]
            sm = cv.mk().poly(f).get() & m
            cv.paint(sm, sp['sash'], grp='sash', shade=1, hi=1)
        if sp.get('strap'):
            f = [self.tp(0.96, -1.4), self.tp(0.96, 1.6), self.tp(0.12, 4.2), self.tp(0.12, 1.6)]
            sm = cv.mk().poly(f).get() & m
            cv.paint(sm, sp['strap'], grp='strap', shade=1, hi=0)
        if sp.get('strap2'):
            f = [self.tp(0.9, 2.6), self.tp(0.9, 4.6), self.tp(0.14, -1.2), self.tp(0.14, -3.0)]
            sm = cv.mk().poly(f).get() & m
            cv.paint(sm, sp['strap2'], grp='strap2', shade=1, hi=0)
        if sp.get('belt'):
            f = [self.tp(0.04, -3.6), self.tp(0.04, 3.8), self.tp(0.2, 3.8), self.tp(0.2, -3.6)]
            cv.paint(cv.mk().poly(f).get(), sp['belt'], grp='belt', shade=1, hi=1)
            q = self.tp(0.12, 3.0)
            cv.px(q[0], q[1], sp.get('buckle', (214, 176, 84)))
            cv.px(q[0] - 1, q[1], dark(sp.get('buckle', (214, 176, 84)), 0.3))
        if sp.get('rags'):
            col = sp['rags']
            for i, (x, ln) in enumerate([(-3.0, 6), (-0.8, 8), (1.6, 5), (3.4, 7)]):
                a = add(j['hip'], (x * s, -0.5 * s))
                bpt = add(a, (-0.6 + 0.3 * math.sin(i + self.p['sway']), ln * s))
                cv.paint(cv.mk().cap(a, 1.1 * s, bpt, 0.7 * s).get(), col, grp='rag%d' % i, shade=1, hi=0)

    def draw_pauldron(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        b = sp.get('build', 1.0)
        m = self.torso_m
        if sp.get('pauldronN'):
            c = j['shN']
            pm = cv.mk().ell(c[0] - 0.4, c[1] + 0.2, 3.9 * s, 3.3 * s).get()
            cv.paint(pm, sp['pauldronN'], grp='pauld', shade=2, hi=1)
            cv.px(c[0] - 1.2, c[1] - 1.2, lite(sp['pauldronN'], 0.6))
            if sp.get('spikes'):
                for dx, h in ((-2.6, 5.5), (0.2, 7.0), (2.8, 5.0)):
                    tri = cv.mk().poly([(c[0] + dx - 1.5 * s, c[1] - 2.2 * s), (c[0] + dx, c[1] - (2.2 + h) * s), (c[0] + dx + 1.5 * s, c[1] - 2.2 * s)]).get()
                    cv.paint(tri, sp['pauldronN'], grp='pspike%d' % int(dx * 10), shade=1, hi=1)

    def draw_neck_head(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        hs = j['hs']
        head = sp.get('head', 'face')
        skin = sp['skin']
        nk = cv.mk().cap(j['neck'], 1.9 * s, self.hp(0, 4.0), 1.9 * s)
        if sp.get('neck_col'):
            cv.paint(nk.get(), sp['neck_col'], grp='neck', shade=1, hi=0)
        else:
            cv.paint(nk.get(), dark(skin, 0.18), grp='neck', shade=1, hi=0)
        C = j['C']
        glow = sp.get('eye_glow')
        eye = sp.get('eye', (40, 30, 34))
        if head == 'face':
            hm = cv.mk()
            e = self.hp(0.6, 0.3)
            hm.ell(e[0], e[1], 5.0 * hs, 5.8 * hs)
            e = self.hp(1.5, 2.8)
            hm.ell(e[0], e[1], 3.6 * hs, 3.2 * hs)
            e = self.hp(5.0, 1.0)
            hm.ell(e[0], e[1], 1.15 * hs)
            fm = hm.get()
            cv.paint(fm, skin, grp='head', shade=1, hi=1)
            self.face_m = fm
        elif head == 'skull':
            hm = cv.mk()
            e = self.hp(0.6, -0.5)
            hm.ell(e[0], e[1], 5.3 * hs, 5.5 * hs)
            e = self.hp(2.0, 3.6)
            hm.ell(e[0], e[1], 3.3 * hs, 2.5 * hs)
            fm = hm.get()
            cv.paint(fm, skin, grp='head', shade=1, hi=1)
            self.face_m = fm
        elif head == 'hood':
            hm = cv.mk()
            e = self.hp(-1.0, -0.4)
            hm.ell(e[0], e[1], 7.0 * hs, 7.3 * hs)
            hm.poly([self.hp(-4, -4), self.hp(-9.5 - self.p['sway'] * 0.4, 4), self.hp(-3, 6)])
            e = self.hp(0, 4)
            hm.ell(e[0], e[1], 5.2 * hs, 4.0 * hs)
            fm = hm.get()
            cv.paint(fm, sp['hood'], grp='head', shade=2, hi=1)
            op = cv.mk()
            e = self.hp(3.4, 0.9)
            op.ell(e[0], e[1], 3.6 * hs, 4.3 * hs)
            om = op.get() & fm
            cv.paint(om, (14, 10, 24), grp='hoodin', shade=0, hi=0, line=False, flat=True)
            self.face_m = om
            # skull face glimpse
            if sp.get('hood_face'):
                for q in [self.hp(5.0, 2.6), self.hp(4.2, 3.6), self.hp(5.2, 3.6)]:
                    cv.px(q[0], q[1], sp['hood_face'])
        elif head == 'ghost':
            hm = cv.mk()
            e = self.hp(0.6, -0.4)
            hm.ell(e[0], e[1], 5.4 * hs, 6.8 * hs)
            hm.poly([self.hp(-3, -5), self.hp(-8.5 - self.p['sway'] * 0.5, -3), self.hp(-9, 5), self.hp(-6.5, 10), self.hp(-2, 3)])
            hm.poly([self.hp(-1, 4), self.hp(2, 4), self.hp(1.5, 10 + self.p['sway'] * 0.2), self.hp(-1.5, 9)])
            fm = hm.get()
            cv.paint(fm, skin, grp='head', shade=2, hi=1, alpha=1.0)
            self.face_m = fm
            sk = cv.mk()
            for ex in (1.4, 4.6):
                e = self.hp(ex, -0.6)
                sk.ell(e[0], e[1], 1.5 * hs, 2.1 * hs)
            e = self.hp(3.4, 4.2)
            sk.ell(e[0], e[1], 1.5 * hs, 2.0 * hs)
            cv.paint(sk.get() & fm, (14, 16, 44), grp='ghostface', shade=0, hi=0, line=False, flat=True)
            for ex in (1.4, 4.6):
                q = self.hp(ex + 0.3, -1.0)
                cv.px(q[0], q[1], (240, 248, 255))
                self.fxl.append(('glow', (q[0] + 0.5, q[1] + 0.5), 2.2, (200, 230, 255), 0.25))
        elif head == 'helmet':
            hm = cv.mk()
            e = self.hp(0.4, 0.0)
            hm.ell(e[0], e[1], 6.2 * hs, 6.6 * hs)
            e = self.hp(1.6, 3.4)
            hm.ell(e[0], e[1], 4.7 * hs, 3.6 * hs)
            fm = hm.get()
            cv.paint(fm, sp['helm'], grp='head', shade=2, hi=1)
            sl = cv.mk().poly([self.hp(1.2, -1.8), self.hp(7, -1.4), self.hp(7, 0.4), self.hp(1.2, 0.2)]).get() & fm
            cv.paint(sl, (12, 8, 18), grp='visor', shade=0, hi=0, line=False, flat=True)
            self.face_m = fm
            if sp.get('helm_stripe'):
                st = cv.mk().cap(self.hp(0.5, -6.5), 0.9 * hs, self.hp(-0.5, 1.5), 0.9 * hs).get() & fm
                cv.paint(st, sp['helm_stripe'], grp='hstripe', shade=0, hi=0, line=False)
        # eyes / face details
        if head == 'face':
            ex = self.hp(3.0, -0.3)
            if glow:
                self.px2(ex, glow)
                self.fxl.append(('glow', (ex[0], ex[1] + 0.5), 2.6, glow, 0.35))
            else:
                self.px2(ex, eye)
                wp = self.hp(2.0, -0.3)
                cv.px(wp[0], wp[1], lite(skin, 0.6))
            br = self.hp(2.9, -2.0)
            brc = sp.get('brow', dark(skin, 0.55))
            cv.px(br[0], br[1], brc)
            br2 = self.hp(3.9, -1.9)
            cv.px(br2[0], br2[1], brc)
            mo = self.hp(4.0, 3.5)
            if sp.get('open_mouth'):
                cv.px(mo[0], mo[1], (60, 20, 28))
                cv.px(mo[0], mo[1] + 1, (60, 20, 28))
                cv.px(mo[0] - 1, mo[1], (60, 20, 28))
            else:
                cv.px(mo[0], mo[1], dark(skin, 0.5))
                cv.px(mo[0] + 1, mo[1] - 0.2, dark(skin, 0.4))
            for q in sp.get('scars', []):
                w = self.hp(*q)
                cv.px(w[0], w[1], sp.get('scar_col', dark(skin, 0.55)))
        elif head == 'skull':
            sk = cv.mk()
            e = self.hp(3.0, -0.6)
            sk.ell(e[0], e[1], 1.7 * hs, 2.0 * hs)
            sm = sk.get() & self.face_m
            cv.paint(sm, (20, 14, 26), grp='sock', shade=0, hi=0, line=False, flat=True)
            ex = self.hp(3.2, -0.5)
            if glow:
                cv.px(ex[0], ex[1], glow)
                self.fxl.append(('glow', (ex[0] + 0.5, ex[1] + 0.5), 2.6, glow, 0.35))
            q = self.hp(5.6, 1.9)
            cv.px(q[0], q[1], (24, 16, 26))
            for i in range(4):
                q = self.hp(2.6 + i * 1.0, 4.1)
                cv.px(q[0], q[1], (240, 234, 214) if i % 2 == 0 else (70, 56, 60))
            q = self.hp(0.2, -2.0)
            cv.px(q[0], q[1], dark(skin, 0.4))
        elif head in ('hood', 'helmet'):
            if glow:
                if head == 'hood':
                    pts = [self.hp(3.4, 0.6), self.hp(5.4, 0.6)]
                else:
                    pts = [self.hp(4.6, -0.9)]
                for q in pts:
                    cv.px(q[0], q[1], glow)
                    self.fxl.append(('glow', (q[0] + 0.5, q[1] + 0.5), 2.4, glow, 0.3))
        # ear
        if head == 'face':
            q = self.hp(-0.9, 1.0)
            cv.paint(cv.mk().ell(q[0], q[1], 1.0 * hs, 1.5 * hs).get() & self.face_m, dark(skin, 0.2), grp='ear', shade=0, hi=0, line=False)
        # hair
        if head == 'face':
            self.draw_hair()
        if sp.get('beard'):
            bm = cv.mk().poly([self.hp(1.0, 2.2), self.hp(6.2, 2.6), self.hp(5.4, 7.0), self.hp(2.2, 10.5), self.hp(-1.0, 6.0)]).get()
            cv.paint(bm, sp['beard'], grp='beard', shade=2, hi=1)
            q = self.hp(4.2, 3.3)
            cv.px(q[0], q[1], dark(skin, 0.45))
        if sp.get('stubble'):
            for q in [(2.6, 4.4), (3.8, 4.8), (4.8, 4.2), (1.6, 4.0)]:
                w = self.hp(*q)
                cv.px(w[0], w[1], sp['stubble'])
        if sp.get('headband'):
            hb = cv.mk().cap(self.hp(-1.0, -2.8), 1.0 * hs, self.hp(5.2, -2.6), 1.0 * hs).get()
            cv.paint(hb, sp['headband'], grp='hband', shade=1, hi=0)
            tail = cv.mk().cap(self.hp(-1.4, -2.8), 0.9, self.hp(-6.0 - self.p['sway'] * 0.5, 0.2), 0.5)
            cv.paint(tail.get(), sp['headband'], grp='hband2', shade=0, hi=0)
        if sp.get('crown'):
            col = sp['crown']
            pts = [self.hp(-3.6, -5.2), self.hp(-4.2, -9.6), self.hp(-1.8, -6.6), self.hp(0.4, -10.8), self.hp(2.6, -6.6),
                   self.hp(4.8, -9.8), self.hp(4.6, -5.0)]
            cv.paint(cv.mk().poly(pts).get(), col, grp='crown', shade=1, hi=1)
            q = self.hp(0.4, -6.6)
            cv.px(q[0], q[1], (200, 40, 56))
        if sp.get('horns'):
            col = sp['horns']
            for sgn in (-1,):
                a = self.hp(-2.5, -4.6)
                b = self.hp(-6.0, -9.0)
                c = self.hp(-3.0, -12.5)
                cv.paint(cv.mk().cap(a, 1.7, b, 1.2).cap(b, 1.2, c, 0.35).get(), col, grp='horn', shade=1, hi=1)
        if sp.get('plume'):
            col = sp['plume']
            a = self.hp(-0.5, -6.6)
            b = self.hp(-6.0 - self.p['sway'] * 0.4, -9.0)
            c = self.hp(-10.0 - self.p['sway'], -4.0 + self.p['wind'] * -2)
            cv.paint(cv.mk().cap(a, 1.9, b, 1.5).cap(b, 1.5, c, 0.5).get(), col, grp='plume', shade=1, hi=1)

    def px2(self, q, col):
        self.cv.px(q[0], q[1], col)
        self.cv.px(q[0], q[1] + 1, dark(col, 0.25))

    def draw_hair(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        h = sp.get('hair')
        if not h:
            return
        hs = j['hs']
        st, col = h['style'], h['col']
        cap = cv.mk()
        e = self.hp(-1.3, -1.9)
        cap.ell(e[0], e[1], 5.9 * hs, 6.0 * hs)
        if st == 'long':
            cap.poly([self.hp(-5.5, 0), self.hp(-7.5, 7), self.hp(-1, 11), self.hp(1, 3)])
        if st == 'hood':
            e2 = self.hp(-1.4, -1.5)
            cap.ell(e2[0], e2[1], 6.8 * hs, 7.0 * hs)
            cap.poly([self.hp(-4, -5), self.hp(-9.5 - self.p['sway'] * 0.4, 3), self.hp(-6, 9), self.hp(-1, 5)])
        capm = cap.get()
        cut = cv.mk().poly([self.hp(1.4, -3.0), self.hp(4.8, -2.4), self.hp(7.8, -0.8), self.hp(7.8, 12), self.hp(-1.0, 12),
                            self.hp(-1.0, 2.6), self.hp(-0.2, -0.6)]).get()
        hm = capm & ~cut
        if st == 'long':
            cutl = cv.mk().poly([self.hp(1.4, -3.0), self.hp(4.8, -2.4), self.hp(7.8, -0.8), self.hp(7.8, 12), self.hp(-0.3, 12),
                                 self.hp(-0.3, 5.8), self.hp(0.3, -0.6)]).get()
            hm = capm & ~cutl
        extra = cv.mk()
        if st == 'spiky':
            extra.poly([self.hp(-3, -5), self.hp(-6.5, -9.5), self.hp(-0.6, -6.2)])
            extra.poly([self.hp(0, -6.0), self.hp(-1.8, -11.5), self.hp(2.8, -6.0)])
            extra.poly([self.hp(2.6, -5.6), self.hp(6.0, -9.8), self.hp(5.6, -4.0)])
            extra.poly([self.hp(-5, -3), self.hp(-11, -3.6), self.hp(-5.5, 0.8)])
            extra.poly([self.hp(-4, 1), self.hp(-9, 3.4), self.hp(-3.5, 4)])
            extra.poly([self.hp(3.2, -3.2), self.hp(7.2, -0.6), self.hp(2.6, -1.6)])
        elif st == 'swept':
            extra.poly([self.hp(-3, -5.5), self.hp(-9, -6), self.hp(-4.5, -1)])
            extra.poly([self.hp(1.0, -6.0), self.hp(6.4, -7.6), self.hp(5.0, -3.6)])
            extra.poly([self.hp(3.0, -3.2), self.hp(7.4, -1.0), self.hp(2.8, -1.8)])
        elif st == 'short':
            extra.poly([self.hp(3.0, -3.2), self.hp(6.6, -0.8), self.hp(2.6, -1.6)])
            extra.poly([self.hp(-4.5, -3.5), self.hp(-8.0, -1.0), self.hp(-4.0, 0.5)])
        elif st == 'messy':
            extra.poly([self.hp(-3, -5), self.hp(-5.5, -8.5), self.hp(0, -6.2)])
            extra.poly([self.hp(1, -6.0), self.hp(3.6, -9.2), self.hp(4.4, -5.0)])
            extra.poly([self.hp(-5, -2), self.hp(-9, -1.6 + self.p['sway'] * 0.1), self.hp(-5.5, 2.4)])
            extra.poly([self.hp(3.0, -3.2), self.hp(6.6, -0.2), self.hp(2.4, -1.6)])
        elif st == 'ponytail':
            extra.poly([self.hp(3.0, -3.2), self.hp(6.4, -0.6), self.hp(2.6, -1.6)])
        elif st == 'hood':
            pass
        if st == 'ponytail':
            a = self.hp(-5.0, -2.2)
            b = self.hp(-8.6 - self.p['sway'] * 0.4, 2.0)
            c = self.hp(-9.0 - self.p['sway'] * 0.9 - self.p['wind'] * 4, 8.0 - self.p['wind'] * 5)
            tail = cv.mk().cap(a, 2.0 * hs, b, 1.9 * hs).cap(b, 1.9 * hs, c, 0.6)
            cv.paint(tail.get(), col, grp='ptail', shade=2, hi=1)
            q = self.hp(-5.2, -2.2)
            cv.paint(cv.mk().ell(q[0], q[1], 1.2).get(), h.get('tie', (150, 50, 50)), grp='ptie', shade=0, hi=0)
        full = hm | extra.get()
        if st == 'bald':
            return
        cv.paint(full, col, grp='hair', shade=2, hi=1)
        if st == 'hood':
            fr = cv.mk().poly([self.hp(1.0, -3.2), self.hp(5.2, -2.6), self.hp(3.0, -0.4), self.hp(0.6, 0.2)]).get() & self.face_m
            cv.paint(fr, h.get('fringe', (52, 36, 46)), grp='fringe', shade=0, hi=1, line=False)
            rim = cv.mk().cap(self.hp(0.6, -3.4), 0.7, self.hp(5.8, -2.4), 0.7).get()
            cv.paint(rim & full, lite(col, 0.25), grp='hoodrim', shade=0, hi=0, line=False)
            return
        # strands
        for q in [(-1.5, -4.0), (0.5, -4.6), (2.2, -3.6)]:
            w = self.hp(*q)
            cv.px(w[0], w[1], lite(col, 0.4))

    def draw_cape(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        c = sp.get('cape')
        if not c or abs(self.j['tor']) > 55:
            return
        col = c['col']
        p = self.p
        shb = self.tp(0.95, -3.6)
        mid = self.tp(0.45, -4.6)
        ln = c.get('len', 24) * s
        wind = p['wind']
        sw = p['sway'] * 0.6
        hipp = j['hip']
        pts = [shb, add(shb, (-1.0, 1)), mid]
        n = 6
        for i in range(n + 1):
            t = i / n
            x = hipp[0] - 3.2 * s - t * 6.0 * c.get('w', 1.0) * s - wind * (6 + t * 10) * s - sw * (1 - t)
            y = hipp[1] + ln * (0.86 + 0.14 * (i % 2)) - wind * 10 * s * (1 - t) - (i % 2) * 1.2
            pts.append((x, y))
        pts += [add(hipp, (0.5, 0)), self.tp(0.8, -1.0)]
        cv.paint(cv.mk().poly(pts).get(), col, grp='cape', shade=3, hi=1)
        # inner fold line
        a = self.tp(0.55, -4.4)
        b = (hipp[0] - 6 * s - wind * 8 * s, hipp[1] + ln * 0.8)
        for i in range(8):
            q = lerp2(a, b, i / 7)
            cv.px(q[0], q[1], dark(col, 0.45))

    def draw_back_items(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        self.draw_cape()
        if sp.get('backpack'):
            col = sp['backpack']
            pm = cv.mk().poly([self.tp(0.18, -4.0), self.tp(0.9, -4.0), self.tp(1.0, -9.6), self.tp(0.9, -11.6),
                               self.tp(0.2, -11.6), self.tp(0.05, -8.0)]).get()
            cv.paint(pm, col, grp='pack', shade=2, hi=1)
            roll = cv.mk().cap(self.tp(1.0, -10.5), 2.2 * s, self.tp(1.0, -5.0), 2.2 * s).get()
            cv.paint(roll, sp.get('bedroll', (130, 120, 96)), grp='pack2', shade=2, hi=1)
            q = self.tp(0.55, -8.0)
            cv.px(q[0], q[1], sp.get('buckle', (214, 176, 84)))
        if sp.get('quiver'):
            a = self.tp(0.85, -3.8)
            b = self.tp(0.1, -7.2)
            cv.paint(cv.mk().cap(a, 2.0 * s, b, 2.0 * s).get(), sp['quiver'], grp='quiv', shade=2, hi=1)
            for i in range(3):
                t = self.tp(0.95 + i * 0.03, -3.4 - i * 0.9)
                cv.paint(cv.mk().cap(t, 0.5, add(t, (-2.0 + i, -4.5)), 0.4).get(), (190, 180, 160), shade=0, hi=0, grp='arrw%d' % i, line=False)
        if sp.get('sheath'):
            a = self.tp(0.1, -3.2)
            b = add(a, uv(-120, 18 * s))
            cv.paint(cv.mk().cap(a, 1.5 * s, b, 1.2 * s).get(), sp['sheath'], grp='sheath', shade=1, hi=1)
        if sp.get('scarf'):
            col = sp['scarf']
            n = self.j['neck']
            tail = cv.mk().cap(add(n, (-1.5, 1.2)), 1.7 * s, add(n, (-7 * s - self.p['wind'] * 7 - self.p['sway'] * 0.5, 2.5 + self.p['sway'] * 0.1 - self.p['wind'] * 2)), 1.0)
            cv.paint(tail.get(), col, grp='scarf', shade=1, hi=1)

    def draw_front_scarf(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        if sp.get('mantle'):
            col = sp['mantle']
            n = j['neck']
            sw = self.p['sway'] * 0.3
            pts = [self.tp(1.04, -5.0), self.tp(1.04, 4.4), self.tp(0.72, 6.2), self.tp(0.5, 5.0), self.tp(0.42, 3.0),
                   self.tp(0.56, 1.0), self.tp(0.4, -1.5), self.tp(0.58, -3.4), self.tp(0.46, -5.4 - sw)]
            cv.paint(cv.mk().poly(pts).get(), col, grp='mantle', shade=2, hi=1)
        if sp.get('scarf'):
            n = j['neck']
            cv.paint(cv.mk().cap(add(n, (-2.4, 0.6)), 2.1 * s, add(n, (2.4, 0.9)), 2.0 * s).get(), sp['scarf'], grp='scarf2', shade=1, hi=1)
        if sp.get('collar'):
            n = j['neck']
            cv.paint(cv.mk().cap(add(n, (-2.8, 0.8)), 2.1 * s, add(n, (2.8, 1.0)), 2.0 * s).get(), sp['collar'], grp='coll', shade=1, hi=1)

    def draw_robe(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        col = sp['robe']
        hip = j['hip']
        p = self.p
        sw = p['sway']
        pts = [self.tp(0.96, -3.9), self.tp(0.3, -4.6)]
        if sp.get('tail'):
            pts += [(hip[0] - 8 - sw - p['wind'] * 6, hip[1] + 4 * s), (hip[0] - 13 - sw * 1.4, hip[1] + 8 * s),
                    (hip[0] - 9 - sw, hip[1] + 9 * s), (hip[0] - 11 - sw * 1.2, hip[1] + 14 * s),
                    (hip[0] - 5 - sw * 0.6, hip[1] + 10 * s), (hip[0] - 4 - sw * 0.5, hip[1] + 17 * s),
                    (hip[0] + 0.5, hip[1] + 11 * s), (hip[0] + 2.5, hip[1] + 15 * s), (hip[0] + 5.0, hip[1] + 9 * s),
                    (hip[0] + 6.2, hip[1] + 4 * s)]
        else:
            hemy = self.gy - 1.5
            n = 8
            for i in range(n + 1):
                t = i / n
                x = hip[0] - 7.2 * s + t * 15.0 * s - sw * 0.5 * (1 - t)
                y = hemy - (1.4 if i % 2 else 0) * (1 if sp.get('tatter') else 0)
                pts.append((x, y))
        pts += [self.tp(0.3, 4.9), self.tp(0.96, 4.1)]
        rm = cv.mk().poly(pts).get()
        cv.paint(rm, col, grp='robe', shade=3, hi=1)
        # fold lines (continuous) / ghostly streaks
        if sp.get('tail'):
            for k, (u0, v0, dx, dy) in enumerate([(0.3, -2.8, -4, 11), (0.3, 0.4, -2, 13), (0.3, 3.0, 1, 10)]):
                a0 = self.tp(u0, v0)
                for t in range(0, 21):
                    q = (a0[0] + dx * t / 20.0, a0[1] + dy * t / 20.0)
                    xi, yi = int(q[0]), int(q[1])
                    if 0 <= xi < self.W and 0 <= yi < self.H and rm[yi, xi]:
                        cv.px(q[0], q[1], lite(col, 0.32))
        else:
            for k in range(3):
                a = self.tp(0.25, -2.0 + k * 2.4)
                b = (a[0] - 1.5 + k, self.gy - 4)
                for t in range(25):
                    q = lerp2(a, b, t / 24)
                    xi, yi = int(q[0]), int(q[1])
                    if 0 <= xi < self.W and 0 <= yi < self.H and rm[yi, xi]:
                        cv.px(q[0], q[1], dark(col, 0.45))
        if sp.get('trim'):
            for t in range(0, 10):
                pass

    def draw_weapon(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        w = sp.get('weapon')
        if not w or self.p.get('noweap'):
            return
        h = j['hN']
        wa = j['wa']
        d = uv(wa, 1.0)
        pr = (-d[1], d[0])
        t = w['t']
        if t in ('sword', 'greatsword'):
            L = w['len'] * s
            wd = w.get('w', 1.5) * s
            g0 = add(h, mul(d, 0.7 * s))
            grip = cv.mk().cap(add(h, mul(d, -3.2 * s)), 0.95 * s, add(h, mul(d, 0.4 * s)), 0.95 * s).get()
            cv.paint(grip, w.get('grip', (70, 44, 36)), grp='wgrip', shade=1, hi=0)
            pom = add(h, mul(d, -3.5 * s))
            cv.paint(cv.mk().ell(pom[0], pom[1], 1.2 * s).get(), w.get('guard', (150, 120, 70)), grp='wpom', shade=1, hi=1)
            gd = cv.mk().cap(add(g0, mul(pr, -2.6 * s)), 0.8 * s, add(g0, mul(pr, 2.6 * s)), 0.8 * s).get()
            cv.paint(gd, w.get('guard', (150, 120, 70)), grp='wguard', shade=1, hi=1)
            b0 = add(g0, mul(d, 0.6 * s))
            tip = add(g0, mul(d, L))
            mid = add(g0, mul(d, L * 0.82))
            bm = cv.mk().poly([add(b0, mul(pr, wd)), add(mid, mul(pr, wd * 0.85)), tip, add(mid, mul(pr, -wd * 0.85)), add(b0, mul(pr, -wd))]).get()
            bc = w.get('blade', (170, 176, 188))
            cv.paint(bm, bc, grp='wblade', shade=1, hi=1, hcol=lite(bc, 0.5))
            # fuller
            for i in range(3, int(L * 0.7), 1):
                q = add(g0, add(mul(d, i), mul(pr, -wd * 0.35)))
                cv.px(q[0], q[1], dark(bc, 0.22))
            if w.get('serrated'):
                for i in range(3, int(L * 0.85), 2):
                    q = add(g0, add(mul(d, i), mul(pr, wd * 0.95)))
                    cv.px(q[0], q[1], dark(bc, 0.45))
            if w.get('rust'):
                rc = w['rust']
                for k in (0.3, 0.45, 0.6, 0.72):
                    q = add(g0, add(mul(d, L * k), mul(pr, (0.3 if int(k * 10) % 2 else -0.5))))
                    cv.px(q[0], q[1], rc)
                    cv.px(q[0] + 1, q[1], dark(rc, 0.3))
            if w.get('glow'):
                for k in (0.35, 0.6):
                    q = add(g0, mul(d, L * k))
                    cv.px(q[0], q[1], w['glow'])
                self.fxl.append(('glow', add(g0, mul(d, L * 0.5)), 3.2 * s, w['glow'], 0.18))
        elif t == 'spear':
            L = w['len'] * s
            a = add(h, mul(d, -w.get('back', 10) * s))
            b = add(h, mul(d, L))
            cv.paint(cv.mk().cap(a, 0.9 * s, b, 0.9 * s).get(), w.get('shaft', (110, 78, 50)), grp='wshaft', shade=1, hi=0)
            tip = add(b, mul(d, 6.5 * s))
            hd = cv.mk().poly([b, add(add(b, mul(d, 2.2 * s)), mul(pr, 1.8 * s)), tip, add(add(b, mul(d, 2.2 * s)), mul(pr, -1.8 * s))]).get()
            cv.paint(hd, w.get('head', (180, 186, 196)), grp='whead', shade=1, hi=1)
        elif t == 'staff':
            L = w['len'] * s
            a = add(h, mul(d, -w.get('back', 9) * s))
            b = add(h, mul(d, L))
            cv.paint(cv.mk().cap(a, 0.95 * s, b, 0.95 * s).get(), w.get('shaft', (84, 58, 44)), grp='wshaft', shade=1, hi=0)
            top = add(b, mul(d, 1.2 * s))
            orn = w.get('orn', 'orb')
            if orn == 'orb':
                cv.paint(cv.mk().ell(top[0], top[1], 2.6 * s).get(), w['orb'], grp='worb', shade=1, hi=1)
                cv.px(top[0] - 0.8, top[1] - 0.8, (255, 255, 255))
                self.orb_pos = top
                self.fxl.append(('glow', top, 5.0 * s, w['orb'], 0.55 + 0.3 * self.p.get('fx_pulse', 0)))
            elif orn == 'crystal':
                cr = cv.mk().poly([(top[0], top[1] - 5.0 * s), (top[0] + 2.4 * s, top[1] - 1.2 * s), (top[0], top[1] + 2.6 * s), (top[0] - 2.4 * s, top[1] - 1.2 * s)]).get()
                cv.paint(cr, w['orb'], grp='worb', shade=1, hi=1, hcol=(235, 252, 255))
                self.orb_pos = (top[0], top[1] - 1.2 * s)
                self.fxl.append(('glow', (top[0], top[1] - 1.2 * s), 5.0 * s, w['orb'], 0.4 + 0.3 * self.p.get('fx_pulse', 0)))
            elif orn == 'plain':
                pass
            elif orn == 'skull':
                cv.paint(cv.mk().ell(top[0], top[1] - 1.0, 2.8 * s, 2.5 * s).get(), (222, 214, 190), grp='wskull', shade=1, hi=1)
                cv.px(top[0] - 0.4, top[1] - 1.4, (20, 14, 26))
                cv.px(top[0] + 1.0, top[1] - 1.4, (20, 14, 26))
                cv.px(top[0] + 0.3, top[1] + 0.8, (60, 48, 56))
                orb = add(top, mul(d, 4.4 * s))
                cv.paint(cv.mk().ell(orb[0], orb[1], 2.1 * s).get(), w['orb'], grp='worb', shade=1, hi=1)
                cv.px(orb[0] - 0.6, orb[1] - 0.6, (255, 255, 255))
                self.fxl.append(('glow', orb, 5.2 * s, w['orb'], 0.6 + 0.3 * self.p.get('fx_pulse', 0)))
        elif t == 'bow':
            c = h
            R = 9.5 * s
            pts = []
            for i in range(-6, 7):
                tt = i / 6
                pts.append((c[0] + (1 - tt * tt) * 3.6 * s + 0.0, c[1] + tt * R))
            m = cv.mk()
            for i in range(len(pts) - 1):
                m.cap(pts[i], 0.9 * s, pts[i + 1], 0.9 * s)
            cv.paint(m.get(), w.get('wood', (116, 78, 48)), grp='wbow', shade=1, hi=1)
            top, bot = (c[0], c[1] - R), (c[0], c[1] + R)
            nock = (c[0] - 1.0 * s - self.p['draw'] * 8 * s, c[1])
            if self.p['draw'] > 0.05:
                m = cv.mk().cap(top, 0.35, nock, 0.35).cap(nock, 0.35, bot, 0.35)
                cv.paint(m.get(), (220, 214, 196), grp='wstr', shade=0, hi=0, line=False)
                ar = cv.mk().cap(nock, 0.5, (c[0] + 9 * s, c[1]), 0.5)
                cv.paint(ar.get(), (200, 190, 170), grp='warrow', shade=0, hi=0, line=False)
                ah = cv.mk().poly([(c[0] + 9 * s, c[1] - 1.2), (c[0] + 12 * s, c[1]), (c[0] + 9 * s, c[1] + 1.2)])
                cv.paint(ah.get(), (170, 176, 188), grp='warrow', shade=0, hi=0, line=False)
            else:
                m = cv.mk().cap(top, 0.3, bot, 0.3)
                cv.paint(m.get(), (220, 214, 196), grp='wstr', shade=0, hi=0, line=False)

    def draw_shield(self):
        sp, j, s, cv = self.sp, self.j, self.s, self.cv
        sd = sp.get('shield')
        if not sd:
            return
        c = add(j['hF'], (2.2 * s, -0.5 * s))
        m = cv.mk().ell(c[0], c[1], 5.0 * s, 6.6 * s).get()
        cv.paint(m, sd['col'], grp='shield', shade=2, hi=1)
        rim = m & ~(shift(m, 1, 0) & shift(m, -1, 0) & shift(m, 0, 1) & shift(m, 0, -1))
        cv.rgb[rim] = sd.get('rim', (150, 150, 168))
        cv.paint(cv.mk().ell(c[0] - 0.2, c[1], 1.5 * s).get() & m, sd.get('boss', (200, 170, 90)), grp='shield2', shade=0, hi=1, line=False)

    # ------------------------------------------------------------- render
    def render(self):
        cv = self.cv
        self.draw_back_items()
        self.draw_arm(True)
        if not self.sp.get('noleg'):
            self.draw_leg(True)
            self.draw_leg(False)
        if self.sp.get('robe'):
            self.draw_torso()
            self.draw_robe()
        else:
            self.draw_torso()
        self.draw_front_scarf()
        self.draw_neck_head()
        self.draw_shield()
        self.draw_arm(False)
        self.draw_pauldron()
        self.draw_weapon()
        cv.outline(ghost=bool(self.sp.get('ghost')))
        img = cv.image()
        if self.sp.get('ghost'):
            arr = np.array(img).astype(np.float32)
            arr[..., 3] *= self.sp['ghost']
            img = Image.fromarray(arr.astype(np.uint8), 'RGBA')
        for kind, *args in self.fxl:
            if kind == 'glow':
                c, r, col, al = args
                glow_fx(img, c, r, col, al)
        return img


def lerp2(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
