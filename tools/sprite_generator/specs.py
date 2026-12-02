# Character appearance specs (original pixel designs following the project's reference sheet)

# ---- PLAYER: navy spiky hair, peach skin, blue-grey mantle + tattered cape, grey tunic, crossed brown straps
UNDEAD_WARRIOR = dict(
    s=1.0, skin=(228, 184, 154), eye=(70, 76, 100), brow=(48, 52, 92), head='face',
    hair=dict(style='spiky', col=(60, 68, 124)),
    tstyle='tunic', torso=(124, 120, 132), skirt=9, skirt_col=(120, 116, 128), tatter=True,
    strap=(120, 84, 58), strap2=(104, 72, 50), belt=(122, 84, 54), buckle=(196, 160, 90),
    mantle=(70, 78, 128), cape=dict(col=(62, 68, 114), len=27),
    sleeve=(126, 122, 134), sleeve_f=(112, 100, 96), bracer=(118, 86, 60), glove=(104, 74, 52),
    pants=(98, 82, 86), boots=(128, 94, 66), boot_h=0.65,
    weapon=dict(t='sword', len=22, w=1.6, blade=(178, 178, 188), rust=(150, 120, 100), serrated=True, guard=(130, 96, 64), grip=(110, 78, 56)),
    w_idle=152,
)

# ---- ENEMIES
SKELETON = dict(
    s=1.0, skin=(222, 190, 170), head='skull', eye_glow=(255, 190, 110), tstyle='ribs', torso=(218, 184, 164),
    pants=(214, 180, 160), boots=(204, 170, 150), boot_h=0.0, limb=0.7, build=0.85, hs=0.95, hunch=12,
    knee=(232, 200, 182), skirt=0,
    weapon=dict(t='sword', len=20, w=1.2, blade=(190, 198, 210), serrated=True, guard=(120, 94, 70), grip=(90, 64, 50)),
    w_idle=40,
)
ZOMBIE = dict(
    s=1.0, skin=(126, 144, 88), head='face', eye=(246, 236, 120), open_mouth=True, hunch=16, hs=1.05,
    hair=dict(style='bald', col=(60, 56, 40)), tstyle='bare', torso=(126, 144, 88), skirt=4, skirt_col=(98, 88, 64), tatter=True,
    pants=(98, 88, 64), boots=(110, 124, 78), boot_h=0.0, bare_shin=True, shin_col=(126, 144, 88), bare_foot=True,
    scars=[(2.0, 4.6), (3.0, 4.2), (1.0, -1.0)], scar_col=(74, 58, 44), brow=(70, 82, 50), limb=0.95,
    belt=(84, 70, 52), w_idle=None,
)
GHOUL = dict(
    s=1.0, skin=(168, 102, 88), head='face', eye_glow=(255, 238, 130), open_mouth=True, hunch=30, arm=1.25, hs=1.0,
    hair=dict(style='bald', col=(60, 48, 52)), tstyle='bare', torso=(168, 102, 88), skirt=4, skirt_col=(98, 66, 62), tatter=True,
    pants=(160, 96, 82), boots=(150, 92, 80), bare_foot=True, boot_h=0.0, claws=True, limb=0.95,
    scars=[(1.4, 4.4), (2.2, 4.6)], scar_col=(110, 60, 56), brow=(110, 62, 56), w_idle=None,
)
BONE_ARCHER = dict(
    s=1.0, skin=(222, 190, 170), head='skull', eye_glow=(255, 190, 110), tstyle='ribs', torso=(218, 184, 164),
    pants=(214, 180, 160), boots=(204, 170, 150), boot_h=0.0, limb=0.7, build=0.85, hs=0.95, hunch=8, knee=(232, 200, 182),
    quiver=(112, 78, 54), weapon=dict(t='bow', wood=(150, 104, 66)), w_idle=0, skirt=0,
)
WRAITH = dict(
    s=1.0, hover=21, ghost=0.88, noleg=True, head='ghost', skin=(98, 136, 216), eye_glow=(210, 236, 255), tstyle='tunic',
    torso=(72, 110, 200), robe=(68, 102, 192), tail=True, claws=True, limb=0.8, hs=1.0, build=0.9,
    pants=(68, 102, 192), boots=(68, 102, 192), belt=None,
)
UNDEAD_KNIGHT = dict(
    s=1.1, skin=(150, 146, 170), head='helmet', helm=(122, 116, 144), eye_glow=(235, 236, 255),
    tstyle='tunic', torso=(86, 78, 104), plate=(124, 118, 146), pauldronN=(136, 130, 160), spikes=True,
    skirt=7, skirt_col=(76, 70, 94), tatter=True, belt=(70, 60, 70), pants=(80, 74, 98), knee=(124, 118, 146),
    boots=(96, 90, 116), boot_h=0.6, build=1.12, hs=0.95, sleeve=(116, 110, 138), sleeve_f=(100, 94, 122), glove=(78, 72, 96),
    cape=dict(col=(98, 92, 120), len=22),
    weapon=dict(t='spear', len=29, back=10, shaft=(104, 78, 62), head=(220, 226, 238)), w_idle=6,
)
NECROMANCER = dict(
    s=1.0, skin=(222, 214, 196), head='hood', hood=(86, 72, 156), hood_face=(236, 230, 210), eye_glow=(150, 232, 255),
    tstyle='tunic', torso=(86, 94, 146), robe=(84, 92, 144), tatter=True, sleeve=(86, 94, 146), sleeve_f=(74, 80, 128),
    pants=(60, 66, 104), boots=(56, 46, 56), boot_h=0.5, belt=(150, 116, 64), buckle=(222, 184, 96), build=0.9, hs=0.98,
    cape=dict(col=(98, 82, 170), len=22), glove=(222, 214, 196),
    weapon=dict(t='staff', len=32, back=8, orn='crystal', orb=(110, 206, 245), shaft=(156, 112, 72)), w_idle=3,
)
GRAVE_KING = dict(
    s=1.55, skin=(226, 216, 198), head='skull', eye_glow=(255, 70, 80), crown=(216, 174, 82),
    tstyle='tunic', torso=(70, 58, 88), plate=(92, 80, 114), pauldronN=(104, 92, 126), spikes=True,
    skirt=8, skirt_col=(104, 48, 112), tatter=True, belt=(152, 112, 62), buckle=(224, 184, 96),
    pants=(60, 52, 78), knee=(100, 88, 122), boots=(48, 42, 60), boot_h=0.6, build=1.35, hs=0.8,
    sleeve=(84, 72, 106), sleeve_f=(72, 62, 94), glove=(42, 36, 52), cape=dict(col=(176, 38, 50), len=21, w=1.7),
    weapon=dict(t='greatsword', len=28, w=2.4, blade=(198, 202, 216), guard=(216, 174, 82), grip=(60, 44, 52), serrated=True),
    w_idle=152,
)

# ---- NPCs (shorter, chunkier, bigger heads like the reference sheet)
VILLAGE_GUARD = dict(
    s=0.95, skin=(214, 168, 136), head='face', eye=(60, 44, 36), stubble=(110, 84, 74), hs=1.08,
    hair=dict(style='short', col=(138, 144, 162)), tstyle='tunic', torso=(132, 98, 76), plate=(122, 128, 146), pauldronN=(130, 136, 154),
    belt=(88, 64, 46), skirt=5, skirt_col=(112, 84, 66), pants=(96, 98, 116), knee=(122, 128, 146), boots=(88, 70, 62), boot_h=0.5,
    sleeve=(118, 122, 140), glove=(100, 80, 64), bracer=(120, 88, 66), build=1.18,
    weapon=dict(t='spear', len=36, back=12, shaft=(124, 84, 60), head=(226, 230, 240)), w_idle=5,
)
LYSA = dict(
    s=0.9, skin=(234, 190, 160), head='face', eye=(70, 54, 50), build=0.88, hs=1.1,
    hair=dict(style='hood', col=(104, 80, 152), fringe=(50, 36, 48)), tstyle='tunic', torso=(110, 82, 150), vest=(96, 66, 120),
    belt=(130, 92, 60), skirt=10, skirt_col=(106, 80, 146), tatter=True, pants=(122, 80, 76), boots=(214, 190, 156), boot_h=0.2,
    sleeve=(110, 82, 150), glove=(234, 190, 160), cape=dict(col=(92, 68, 134), len=22), w_idle=None,
)
NINO = dict(
    s=0.8, skin=(232, 188, 150), head='face', eye=(70, 50, 40), build=0.95, hs=1.15,
    hair=dict(style='messy', col=(226, 186, 104)), tstyle='tunic', torso=(144, 100, 76), vest=(188, 184, 180),
    belt=(100, 68, 46), skirt=3, skirt_col=(144, 100, 76), pants=(106, 118, 150), boots=(150, 106, 72), boot_h=0.35,
    bare_shin=True, shin_col=(232, 188, 150), sleeve=(144, 100, 76), glove=(232, 188, 150),
    backpack=(134, 96, 64), bedroll=(160, 142, 108), w_idle=None, brow=(130, 92, 60),
)
ELDER_MARLOCK = dict(
    s=0.9, hunch=8, skin=(214, 172, 142), head='face', eye=(70, 70, 92), build=1.0, hs=1.08,
    hair=dict(style='long', col=(214, 212, 214)), beard=(236, 236, 240), tstyle='tunic', torso=(118, 92, 78), robe=(114, 88, 76),
    tatter=True, belt=(150, 126, 76), sleeve=(118, 92, 78), sleeve_f=(106, 82, 70), glove=(214, 172, 142),
    pants=(72, 86, 118), boots=(70, 58, 54), boot_h=0.3, brow=(220, 220, 228), collar=(74, 88, 124),
    cape=dict(col=(86, 100, 140), len=22), w_idle=None,
)
MILES = dict(
    s=1.0, skin=(226, 182, 152), head='face', eye=(60, 50, 56), build=1.0, hs=1.06,
    hair=dict(style='spiky', col=(54, 62, 112)), tstyle='tunic', torso=(52, 50, 68), vest=(66, 62, 84),
    belt=(130, 92, 62), skirt=5, skirt_col=(60, 56, 76), pants=(112, 78, 74), boots=(124, 92, 68), boot_h=0.5,
    sleeve=(52, 50, 68), glove=(100, 72, 54), bracer=(120, 88, 64), cape=dict(col=(86, 100, 142), len=28),
    mantle=(90, 104, 146),
    weapon=dict(t='staff', len=36, back=10, orn='plain', shaft=(124, 88, 60)), w_idle=3,
)
