import math
from figure import P

def _sin(i, n): return math.sin(2 * math.pi * i / n)
def _cos(i, n): return math.cos(2 * math.pi * i / n)

def idle(n, arms=None, **kw):
    out = []
    for i in range(n):
        b = _sin(i, n)
        d = dict(bob=0.7 * b, torso=0.7 * b, head=-0.8 * b, aN=(6 + 1.4 * b, 22), aF=(-8 - 1.2 * b, 26),
                 lN=(7, -7), lF=(-6, -4), sway=1.6 * b)
        if arms: d.update(arms)
        d.update(kw)
        out.append(P(**d))
    return out

def walk(n, amp=24, arms=None, torso=3, run=False, arm_base=None, arm_amp=0, lift_amp=0.0, **kw):
    out = []
    for i in range(n):
        c, s = _cos(i, n), _sin(i, n)
        a1, a2 = amp * s, -amp * s
        k = 10 + (60 if run else 38)
        b1 = -(10 + k * max(0.0, c)) if not run else -(14 + k * max(0.0, c))
        b2 = -(10 + k * max(0.0, -c)) if not run else -(14 + k * max(0.0, -c))
        d = dict(lN=(a1, b1), lF=(a2, b2), torso=torso + (2.0 if run else 0.5) * math.cos(4 * math.pi * i / n),
                 aN=(-0.9 * a1 * (1.1 if run else 0.7) + 6, 26 + (40 if run else 0)), aF=(0.9 * a2 * -1 * (1.1 if run else 0.7) - 8 + 0, 28 + (40 if run else 0)),
                 bob=0.5 * abs(c), sway=2.5 * s, wind=0.7 if run else 0.15, head=-torso * 0.5)
        if run:
            d['aN'] = (-1.0 * a1 * 1.1 + 8, 70)
            d['aF'] = (1.0 * a1 * 1.1 - 4, 70)
        if arm_base is not None:
            d['aN'] = (arm_base - arm_amp * s, 18)
            d['aF'] = (arm_base + 4 + arm_amp * s, 22)
        if lift_amp:
            d['lift'] = lift_amp * abs(c)
        if arms: d.update(arms)
        d.update(kw)
        out.append(P(**d))
    return out

STANCE = dict(lN=(-10, -6), lF=(14, -12))

def attack_light(sweep_col=(220, 245, 255)):
    """6 frames: windup, start, strike, strike-end, recover, settle (sword, near-hand)."""
    arc = lambda a0, a1, ro, al=0.8: [('arc', a0, a1, ro - 8, ro, sweep_col, al)]
    return [
        P(torso=-8, head=-3, hx=-1, lN=(-12, -4), lF=(12, -14), aN=(150, 45), wa=-35, aF=(-20, 25), sway=-2),
        P(torso=-2, head=-1, hx=0, lN=(-8, -4), lF=(18, -20), aN=(124, 26), wa=28, aF=(-30, 30), fx=arc(-40, 20, 28, 0.35)),
        P(torso=9, head=2, hx=2, lN=(-20, -6), lF=(34, -30), aN=(96, 6), wa=92, aF=(-40, 24), wind=0.5, fx=arc(10, 100, 33, 0.85)),
        P(torso=15, head=3, hx=3, lN=(-24, -8), lF=(40, -38), aN=(70, -6), wa=138, aF=(-46, 20), wind=0.6, fx=arc(80, 150, 33, 0.65)),
        P(torso=10, hx=3, lN=(-22, -8), lF=(38, -36), aN=(58, 0), wa=150, aF=(-30, 24), sway=3),
        P(torso=3, hx=1, lN=(-8, -6), lF=(12, -10), aN=(36, 22), wa=105, aF=(-16, 26)),
    ]

def attack_heavy(sweep_col=(255, 214, 160)):
    arc = lambda a0, a1, ro, al=0.9: [('arc', a0, a1, ro - 8, ro, sweep_col, al)]
    return [
        P(torso=-10, head=-4, hx=-1, lN=(-14, -10), lF=(20, -34), aN=(160, 40), aF=(150, 44), wa=-45, two=True),
        P(torso=-18, head=-8, hx=-3, lN=(-18, -16), lF=(24, -44), aN=(168, 30), aF=(160, 40), wa=-70, two=True, bob=-1),
        P(torso=-14, head=-6, hx=-3, lN=(-18, -16), lF=(24, -44), aN=(168, 30), aF=(160, 40), wa=-72, two=True, bob=-1.5),
        P(torso=0, head=2, hx=1, lN=(-14, -8), lF=(30, -24), aN=(130, 12), wa=30, two=True, fx=arc(-60, 40, 32, 0.45)),
        P(torso=18, head=6, hx=4, lN=(-26, -10), lF=(44, -42), aN=(80, -4), wa=108, two=True, wind=0.7, fx=arc(30, 130, 34, 0.9)),
        P(torso=26, head=8, hx=5, lN=(-30, -10), lF=(48, -46), aN=(62, -4), wa=166, two=True, wind=0.7, fx=arc(110, 175, 34, 0.7)),
        P(torso=20, head=6, hx=5, lN=(-28, -10), lF=(46, -44), aN=(58, 0), wa=160, two=True, sway=3),
        P(torso=8, hx=2, lN=(-14, -8), lF=(20, -16), aN=(40, 20), wa=110, aF=(-14, 26)),
    ]

def attack_poke(n=6):
    """spear thrust"""
    out = []
    for i, (t, hx, a, w) in enumerate([(-6, -2, 20, 80), (-8, -3, -10, 82), (8, 3, 70, 88), (12, 5, 84, 90), (8, 3, 60, 88), (2, 0, 20, 70)]):
        out.append(P(torso=t, hx=hx, lN=(-14 - i, -6), lF=(22 + i, -22), aN=(a, 10 if i < 2 else -4), wa=w, aF=(-20, 24),
                     fx=[('arc', 82, 98, 20, 30, (240, 240, 255), 0.5)] if i in (2, 3) else None))
    return out

def attack_lunge(n=6):
    """zombie / ghoul: both arms swipe forward"""
    out = []
    keys = [(-10, 60, 50), (-4, 100, 30), (14, 70, 0), (18, 40, -10), (10, 30, 10), (2, 20, 20)]
    for i, (t, ua, ub) in enumerate(keys):
        out.append(P(torso=t, hx=i * 0.6 if i < 4 else 2, lN=(-14, -8), lF=(24, -22), aN=(ua + 10, ub), aF=(ua, ub + 6), head=3 if i > 1 else -3))
    return out

def attack_bow():
    out = []
    for i, d in enumerate([0.0, 0.5, 1.0, 1.0, 0.0, 0.0]):
        out.append(P(torso=-3 if i < 4 else 2, hx=-1, lN=(-8, -5), lF=(10, -8), aN=(86, 2), wa=0, two=True if i < 4 else False,
                     draw=d, aF=(30, 40), head=2, fx=None))
    return out

def attack_cast(col):
    out = []
    for i in range(6):
        out.append(P(torso=[-6, -8, 4, 8, 4, 0][i], hx=[-1, -2, 1, 2, 1, 0][i], lN=(-6, -6), lF=(8, -8),
                     aN=[(20, 40), (100, 20), (84, 6), (84, 6), (60, 10), (30, 20)][i],
                     aF=[(-10, 30), (140, 30), (110, 20), (100, 14), (50, 20), (-10, 30)][i],
                     wa=[3, -12, 14, 18, 8, 3][i], fx=[('orb', 0.0)] if i in (2, 3) else None, lift=0))
    return out

def attack_wraith():
    out = []
    for i in range(6):
        out.append(P(torso=[-6, -10, 6, 10, 4, 0][i], hx=[0, -2, 2, 3, 1, 0][i], lift=[0, 1, 0, 0, 0, 0][i],
                     aN=[(40, 30), (120, 20), (90, 6), (90, 6), (60, 10), (30, 20)][i],
                     aF=[(-20, 30), (130, 24), (96, 8), (96, 8), (70, 10), (0, 30)][i],
                     sway=[0, -3, 4, 5, 2, 0][i], wind=[0, 0, 0.6, 0.7, 0.3, 0][i]))
    return out

def gesture(n=6):
    """NPC talk: free arm gestures"""
    out = []
    for i in range(n):
        s = _sin(i, n)
        out.append(P(bob=0.5 * s, torso=0.8 * s, head=-1 + 1.5 * s, lN=(7, -7), lF=(-6, -4),
                     aN=(6 + s, 22), aF=(70 + 22 * s, 56 - 14 * s), sway=s))
    return out

def hurt():
    return [P(torso=-15, head=-12, hx=-2, lN=(14, -8), lF=(-10, -8), aN=(-34, 24), aF=(46, 26), wa=-110, wind=0.5),
            P(torso=-9, head=-7, hx=-3, lN=(10, -8), lF=(-8, -6), aN=(-20, 24), aF=(30, 28), wa=-90, wind=0.3)]

def death(n=5, fade=False, drop_weapon=False):
    keys = [
        dict(torso=-12, head=-8, hx=-2, lN=(10, -14), lF=(-8, -10), aN=(-34, 30), aF=(44, 30), wa=-110),
        dict(torso=-22, head=-10, hx=-4, lN=(26, -54), lF=(-12, -44), aN=(-50, 20), aF=(50, 24), wa=-105),
        dict(torso=-40, head=-10, hx=-8, lN=(62, -86), lF=(44, -76), aN=(-60, 20), aF=(30, 30), wa=-95),
        dict(torso=-68, head=-8, hx=-12, lift=1.5, lN=(78, -44), lF=(70, -34), aN=(-70, 20), aF=(10, 30), wa=-92),
        dict(torso=-88, head=-4, hx=-14, lift=3.2, lN=(88, -8), lF=(86, -6), aN=(-74, 26), aF=(-40, 30), wa=-90),
    ]
    if n == 7:
        keys = [keys[0], keys[0], keys[1], keys[2], keys[3], keys[4], keys[4]]
        keys[1] = dict(keys[1]); keys[1]['torso'] = -16
    out = []
    for i, k in enumerate(keys):
        d = dict(k)
        if fade:
            d['alpha'] = max(0.0, 1.0 - i / (len(keys) - 0.5))
        if drop_weapon and d['torso'] <= -60:
            d['noweap'] = True
        out.append(P(**d))
    return out

def jump():
    return [P(lift=4, torso=2, lN=(34, -62), lF=(-20, -40), aN=(60, 40), aF=(-50, 30), wind=0.5),
            P(lift=8, torso=0, lN=(48, -80), lF=(10, -66), aN=(80, 30), aF=(-30, 40), wind=0.3),
            P(lift=6, torso=4, lN=(24, -36), lF=(-30, -22), aN=(-40, 36), aF=(40, 30), wind=0.9),
            P(lift=0, torso=8, hx=1, lN=(40, -76), lF=(30, -70), aN=(30, 30), aF=(-24, 36), bob=-2)]

def dash():
    out = []
    for i in range(4):
        out.append(P(torso=34 + i, head=10, hx=2, lN=(56, -78), lF=(-62, -8), aN=(-76, 14), aF=(-56, 20), wa=-82, wind=1.0, sway=6,
                     ghosts=2 if i < 3 else 1))
    return out


# ------------------------------------------------------------------ enemy-specific motion
def attack_smash(arm_hi=165):
    """Zombie: raise both arms overhead, slam down with a lurch forward, shamble back."""
    k = [
        dict(torso=-4, head=-8, hx=-1, lN=(-8, -8), lF=(10, -12), aN=(110, 30), aF=(104, 34)),
        dict(torso=-12, head=-12, hx=-2, lN=(-12, -8), lF=(14, -16), aN=(arm_hi, 14), aF=(arm_hi - 8, 20), bob=-1),
        dict(torso=14, head=8, hx=3, lN=(-22, -8), lF=(30, -28), aN=(100, 0), aF=(94, 4), fx=[('arc', 70, 130, 20, 28, (210, 230, 190), 0.55)]),
        dict(torso=24, head=14, hx=5, lN=(-26, -8), lF=(38, -34), aN=(52, -6), aF=(46, -2)),
        dict(torso=16, head=8, hx=5, lN=(-20, -8), lF=(30, -26), aN=(56, 6), aF=(50, 10)),
        dict(torso=7, head=2, hx=1, lN=(-6, -8), lF=(8, -10), aN=(78, 8), aF=(72, 12)),
    ]
    return [P(**d) for d in k]

def attack_pounce():
    """Ghoul: coil down, spring forward, rake with both claws, land and recover."""
    k = [
        dict(torso=10, head=6, hx=-2, bob=-2, lN=(34, -74), lF=(22, -62), aN=(-34, 24), aF=(-26, 26)),
        dict(torso=18, head=8, hx=1, lift=7, lN=(-26, -12), lF=(-34, -22), aN=(110, 0), aF=(100, 4)),
        dict(torso=26, head=12, hx=4, lift=10, lN=(-44, -30), lF=(-52, -28), aN=(60, -8), aF=(70, -6),
             fx=[('arc', 40, 125, 14, 24, (255, 210, 190), 0.6)]),
        dict(torso=32, head=14, hx=6, lift=6, lN=(-30, -40), lF=(-12, -50), aN=(34, 0), aF=(44, 2),
             fx=[('arc', 100, 160, 14, 24, (255, 190, 170), 0.45)]),
        dict(torso=24, head=10, hx=6, lN=(44, -66), lF=(34, -56), aN=(24, 12), aF=(30, 16)),
        dict(torso=12, head=4, hx=2, lN=(14, -18), lF=(-8, -14), aN=(26, 22), aF=(20, 26)),
    ]
    return [P(**d) for d in k]

def attack_wraith2(col=(170, 230, 255)):
    k = [
        dict(torso=-8, hx=-1, aN=(-30, 28), aF=(-42, 30), sway=-3, fx=[('hand_orb', col, 2.0)]),
        dict(torso=-16, hx=-2, lift=2, aN=(-54, 40), aF=(-66, 42), sway=-5, fx=[('hand_orb', col, 3.6)]),
        dict(torso=10, hx=2, lift=1, aN=(96, 6), aF=(104, 8), sway=4, wind=0.4, fx=[('hand_orb', col, 6.5)]),
        dict(torso=15, hx=3, aN=(100, 4), aF=(106, 6), sway=6, wind=0.7, fx=[('hand_orb', col, 8.0)]),
        dict(torso=6, hx=2, aN=(72, 10), aF=(80, 12), sway=3, wind=0.3, fx=[('hand_orb', col, 3.0)]),
        dict(torso=0, aN=(30, 20), aF=(0, 30)),
    ]
    return [P(**d) for d in k]

def attack_cast2(col=(130, 220, 255)):
    k = [
        dict(torso=-4, hx=-1, aN=(24, 40), aF=(-10, 30), wa=3),
        dict(torso=-10, hx=-2, aN=(140, 22), aF=(140, 30), wa=-10, fx=[('orb', 0.0)]),
        dict(torso=2, hx=0, aN=(118, 12), aF=(124, 22), wa=34, fx=[('orb', 0.0), ('tip_glow', col, 7.0)]),
        dict(torso=10, hx=2, aN=(98, 6), aF=(104, 12), wa=70, fx=[('orb', 0.0), ('tip_glow', col, 11.0)]),
        dict(torso=5, hx=1, aN=(70, 10), aF=(80, 16), wa=46, fx=[('orb', 0.0), ('tip_glow', col, 5.0)]),
        dict(torso=0, aN=(30, 20), aF=(-10, 30), wa=8),
    ]
    return [P(**d) for d in k]

def walk_float(n=8, lean=8):
    out = []
    for i in range(n):
        s, c = _sin(i, n), _cos(i, n)
        out.append(P(lift=1.5 * s, torso=lean + 1.5 * c, head=-3, hx=0.8 * s, sway=4 * s - 1, wind=0.5 + 0.2 * c,
                     aN=(20 + 10 * s, 24), aF=(-14 - 8 * s, 28), bob=0.5 * s))
    return out

def idle_float(n=6):
    out = []
    for i in range(n):
        s = _sin(i, n)
        out.append(P(lift=2.2 * s, torso=1.2 * s, head=-1.0 * s, sway=2.5 * s, wind=0.2, aN=(10 + 4 * s, 26), aF=(-8 - 3 * s, 30), bob=0.5 * s))
    return out

def hurt_float():
    return [P(lift=2, torso=-18, head=-12, hx=-3, aN=(-50, 20), aF=(-60, 24), sway=-6, wind=-0.2),
            P(lift=1, torso=-9, head=-6, hx=-2, aN=(-20, 22), aF=(-30, 26), sway=-3)]
