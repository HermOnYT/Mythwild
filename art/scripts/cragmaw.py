"""Cragmaw, the geode brute: rare. A mountain's bad mood, with crystal growing where it was cracked."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

clear()
ARM = [(.60, -.16, 1.72), (.92, -.06, 1.12), (.84, -.38, .52), (.84, -.62, .20)]
LEG = [(.25, .34, .84), (.36, .10, .52), (.35, .34, .18), (.35, .02, .04)]
EYE, LOOK, ER = (.112, -.915, 1.70), (.42, -.90, .02), .036
bones = {'root': ((0, 0, 0), (0, .2, 0), None), 'hips': ((0, .34, .92), (0, .16, 1.15), 'root'), 'spine': ((0, .16, 1.15), (0, -.08, 1.46), 'hips'), 'chest': ((0, -.08, 1.46), (0, -.34, 1.74), 'spine'),
         'neck': ((0, -.42, 1.66), (0, -.60, 1.70), 'chest'), 'head': ((0, -.60, 1.70), (0, -.96, 1.66), 'neck'), 'jaw': ((0, -.62, 1.58), (0, -.96, 1.46), 'head')}
bones |= quad_legs(ARM, LEG) | lid_bones(EYE, ER)
SK, BEL, STONE = '#6a63a8', '#b09ac8', '#4b4e62'
s = Sculpt(.0112, .14)
s.ball((0, .32, .98), (.36, .31, .30), 'hips', SK); s.ball((0, .10, 1.24), (.44, .38, .36), 'spine', SK); s.ball((0, -.14, 1.56), (.58, .42, .42), 'chest', SK); s.ball((0, -.02, 1.84), (.44, .36, .22), 'chest', SK)
s.ball((0, -.24, 1.10), (.33, .26, .30), 'spine', BEL); s.mirror('ball', (.20, -.46, 1.46), (.23, .14, .18), bone='chest', color=BEL, k=.07)
s.limb((0, -.34, 1.68), (0, -.62, 1.70), .26, .20, 'neck', SK)
s.ball((0, -.74, 1.74), (.20, .22, .165), 'head', SK, k=.08); s.mirror('limb', (.05, -.93, 1.765), (.19, -.84, 1.78), .05, .045, bone='head', color=STONE, k=.03); s.ball((0, -.925, 1.655), (.085, .06, .05), 'head', SK, k=.05)
s.ball((0, -.74, 1.51), (.215, .24, .095), 'jaw', SK, k=.05); s.ball((0, -.80, 1.60), (.15, .21, .05), 'jaw', op='carve', k=.03); s.mirror('ball', EYE, ER * 1.1, bone='head', op='carve', k=.012); s.mirror('ball', (.035, -.985, 1.665), .014, bone='head', op='carve', k=.012)
s.mirror('ball', (.62, -.14, 1.70), (.28, .28, .28), bone='fU.L', color=SK); s.mirror('limb', ARM[0], ARM[1], .22, .165, bone='fU.L', color=SK); s.mirror('ball', (.80, -.22, 1.38), (.16, .17, .22), bone='fU.L', color=SK, k=.06)
s.mirror('limb', ARM[1], ARM[2], .19, .20, bone='fL.L', color=SK, k=.08); s.mirror('ball', (.92, -.20, .88), (.20, .22, .24), bone='fL.L', color=SK, k=.08)
s.mirror('ball', (.84, -.48, .28), (.25, .26, .22), bone='fF.L', color=STONE, k=.06)
for q in range(4):
    x = .84 + (q - 1.5) * .125; s.mirror('limb', (x, -.58, .30), (x, -.72, .13), .082, .074, bone='fF.L', color=STONE, k=.02)
s.mirror('limb', LEG[0], LEG[1], .22, .17, bone='hU.L', color=SK); s.mirror('limb', LEG[1], LEG[2], .15, .125, bone='hL.L', color=SK, k=.06); s.mirror('ball', (.35, .20, .11), (.17, .25, .115), bone='hF.L', color=STONE, k=.05); s.build()
a = Asset('cragmaw', s, bones, tris=16000, soft=.07, csoft=.03)


def paint(P, N, C):
    y, z = P[:, 1], P[:, 2]; v = np.abs(fbm(P * 3.4, 3, 9)); vein = sstep(.018, .004, v) * sstep(.9, 1.2, z) * (np.abs(N[:, 1]) + np.abs(N[:, 0]) > .5) * (y > -.5); C = mix(C, lin('#53e6ff'), vein * .8)
    mth = (np.abs(P[:, 0]) < .155) * (y < -.62) * sstep(1.545, 1.565, z) * sstep(1.655, 1.635, z) * (np.abs(N[:, 2]) > .4); C = mix(C, lin('#6a1838'), mth * .9)
    C = mix(C, lin('#3a3560'), sstep(.3, -.6, N[:, 2]) * .3); C = C * (.97 + .05 * sstep(-.1, .15, noise(P * 8)))[:, None]; return C, .66 - .3 * mth, vein * .8


def disp(P, N):
    mus = .008 * np.abs(np.sin(P[:, 2] * 15 + 4 * noise(P * 4))) * sstep(.2, .5, np.abs(P[:, 0])); f1, f2, c = worley(P * 6.5, 2); st = sstep(.42, .30, P[:, 2]) * (P[:, 1] < .7); return mus + .012 * fbm(P * 5) - .02 * st * (1 - sstep(0, .12, f2 - f1))


a.sculpt(disp, paint); pt = a.parts
eyes(a, EYE, LOOK, ER, iris='#a8fbff', iris2='#2bc4ff', pupil_r=.10, iris_r=.95, sclera='#123048', lid_col='#4a4680', emit=.9, lidded=.55)
rng = np.random.RandomState(11)


def slab(o, d, r, col='#565a70', sink=.35, bone=None, seed=None):
    p, n = s.ray(o, d, 1.2); sd = seed if seed is not None else rng.randint(9999); q = Vector(n.tolist()).to_track_quat('Z', 'Y').to_euler(); pt.rock(p + n * r[2] * (1 - sink * 2) * .6, r, bone or a.at(p), col, sd, 13, 3, rot=[math.degrees(x) for x in q], sharp=34, hi=.8, moss='#4d6b46' if rng.rand() < .35 else None)
    return p, n


for m in (1, -1):
    for z in np.linspace(-20, 75, 4):  # shoulder and arm armour
        for w in (-55, -5, 45):
            d = A(m * C_(math.radians(z)), S_(math.radians(w)) * .9, S_(math.radians(z))); slab((m * .60, -.12, 1.70), d, A(.155, .15, .085) * rng.uniform(.85, 1.15), bone='fU.' + 'LR'[m < 0])
    for i in range(4):
        for w in (-1, 0, 1):
            c = mix(A(ARM[1]), A(ARM[2]), -.05 + .3 * i) * A(m, 1, 1); slab(c, A(m * 1, .45 * w + .2, .12), A(.105, .12, .055) * rng.uniform(.85, 1.15), bone='fL.' + 'LR'[m < 0])
    for q in range(4):
        x = m * (.84 + (q - 1.5) * .125); pt.rock((x, -.70, .235), (.066, .075, .062), 'fF.' + 'LR'[m < 0], '#5d6178', q + 3, 12, 3); pt.rock((x, -.60, .39), (.072, .085, .06), 'fF.' + 'LR'[m < 0], '#5d6178', q + 13, 12, 3)
        pt.horn([(x, -.76, .17), (x, -.86, .12), (x, -.89, .015)], [.05, .036, .003], 'fF.' + 'LR'[m < 0], '#2c2e3c', '#8f93a8', n=9, sides=8, rough=.4)
    for q in (-1, 0, 1):
        pt.rock((m * (.35 + q * .10), -.03 + abs(q) * .03, .055), (.062, .085, .058), 'hF.' + 'LR'[m < 0], '#5d6178', q + 23, 12, 3)
    slab((m * .34, .15, .55), (m * .4, -1, .1), (.13, .13, .07), bone='hL.' + 'LR'[m < 0])
    pt.horn([(m * .165, -.84, 1.545), (m * .235, -.98, 1.60), (m * .245, -1.05, 1.74), (m * .20, -1.04, 1.85)], [.050, .046, .030, .003], 'jaw', '#c9b08a', '#fff3d6', n=16, sides=11, rings=5, ringdepth=.07, rough=.35)
    for i in range(4):
        pt.horn([(m * (.025 + .04 * i), -.965 + .035 * i, 1.575), (m * (.025 + .04 * i), -.970 + .035 * i, 1.625)], [.018, .003], 'jaw', '#d9c49a', '#fff3d6', n=4, sides=7, rough=.3)
    pt.rock((m * .14, -.83, 1.85), (.09, .12, .06), 'head', '#565a70', 40 + (m > 0), 13, 4)
pt.rock((0, -.86, 1.86), (.085, .11, .06), 'head', '#626680', 51, 13, 4)
for i in range(30):  # spinal slabs and the crystal garden
    f = i / 29; x = rng.uniform(-.34, .34); c = A(x * .5, .16 - .20 * f, 1.10 + .65 * f); d = A(x * 1.7, 1.0 - .75 * f, .15 + 1.15 * f); p, n = slab(c, d, A(.15, .15, .075) * rng.uniform(.8, 1.2))
for i in range(34):
    x = rng.uniform(-1, 1); f = rng.rand(); c = A(x * .30, .05 - .1 * f, 1.35 + .35 * f); d = A(x * .9, .75 - .55 * f, .55 + .75 * f); p, n = s.ray(c, d, 1.2); big = (1 - abs(abs(x) - .55)) ** 2; h = .16 + .42 * big * rng.uniform(.5, 1); pt.crystal(p, unit(n * .7 + A(x * .65, .35, .75) + rng.normal(size=3) * .22), h, h * .20 + .015, a.at(p), '#0f6fb8', '#7df4ff', emit=.34, seed=i)
for m in (1, -1):
    for i in range(5):
        p, n = s.ray((m * .62, -.10, 1.72), (m * (.7 + .1 * i), .5 - .25 * i, .8), .8); h = .15 + .14 * rng.rand(); pt.crystal(p, unit(n + rng.normal(size=3) * .3), h, h * .22, 'fU.' + 'LR'[m < 0], '#0f6fb8', '#7df4ff', emit=.34, seed=60 + i)
a.build(); R = Rig(a.arm, exaggerate={'head': 1.28, 'fF.L': 1.18, 'fF.R': 1.18}); X = a.eye_axes; HL, HR, FL, FR = leg('h', 'L'), leg('h', 'R'), leg('f', 'L'), leg('f', 'R'); JW = -6


def plant(p):
    for c in ALL4:
        p.ik(c)


def idle(p, t):
    s1 = S_(t * TAU); plant(p); p.mv('hips', 0, 0, .012 * s1 - .02).rot('spine', x=1.5 * s1).rot('chest', x=2 * S_(t * TAU - .5)).mv('chest', 0, 0, .02 * s1).rot('head', x=-3 * s1, z=8 * S_(t * TAU + 1)).rot('jaw', x=JW + 3 * s1); p.scl('chest', 1 + .012 * s1); lids(p, X, blink(t, .5) * .6, .1, 8)


def idle2(p, t):  # drums its chest, exhales
    k = keys(t, (0, 0), (.18, 1), (.70, 1), (.86, 0)); q = S_(t * TAU * 6); p.ik(HL).ik(HR); p.mv('hips', 0, .12 * k, .10 * k).rot('hips', x=-20 * k).rot('chest', x=-12 * k, z=4 * q * k).rot('head', x=10 * k - 12 * k * (t > .4)).rot('jaw', x=JW + 22 * k * (t > .3)); tb = k
    for sd, m, o in (('L', 1, q), ('R', -1, -q)):
        p.ik(leg('f', sd), m * -.36 * tb, (-.30 - .10 * o) * tb, (.86 + .1 * o) * tb, -20 * tb)
    lids(p, X, .1 * k, .2, 14)


def walk(p, t):  # knuckle walk
    gait(p, t, [(HL, 0), (FL, .25), (HR, .5), (FR, .75)], .60, .16, .64, toe=14); s1 = S_(t * TAU); p.mv('hips', .05 * s1, 0, .02 * S_(2 * t * TAU) - .045).rot('hips', y=4 * s1, z=5 * s1).rot('chest', z=-9 * s1, y=-4 * s1).rot('head', z=5 * s1, x=3 * S_(2 * t * TAU)).rot('jaw', x=JW); lids(p, X, 0, .1, 8)


def run(p, t):  # gorilla bound
    gait(p, t, [(HL, 0), (HR, .06), (FL, .48), (FR, .54)], 1.05, .30, .44, toe=22); s1 = S_(t * TAU + .3); p.mv('hips', 0, 0, .10 * S_(t * TAU + 1.4) - .04).rot('hips', x=12 * s1).rot('spine', x=-8 * s1).rot('chest', x=-8 * s1).rot('head', x=6 * s1 - 5).rot('jaw', x=4 + 6 * s1); lids(p, X, .1, .2, 14)


def turn(p, t):
    gait(p, t, [(HL, 0), (FL, .5), (HR, .5), (FR, 0)], .16, .10); p.mv('hips', 0, 0, -.03).rot('chest', z=8).rot('neck', z=14).rot('head', z=12).rot('jaw', x=JW); lids(p, X, 0, .1, 8)


def jump(p, t):
    h = keys(t, (.26, 0), (.52, 1), (.78, 0)); c = keys(t, (0, 0), (.2, 1), (.34, -.2), (.76, 0), (.84, 1), (1, 0)); p.mv('hips', 0, 0, .8 * h - .2 * c).rot('hips', x=10 * c - 10 * h)
    for ch in ALL4:
        p.ik(ch, 0, (-.12 if ch[0][0] == 'f' else .05) * h, .85 * h, 20 * h)
    p.rot('jaw', x=JW + 16 * h); lids(p, X, .1, .2, 12)


def attack(p, t):  # both fists overhead, then the ground loses
    w = keys(t, (0, 0), (.36, 1), (.47, 0)); g = keys(t, (.38, 0), (.48, 1), (.66, 1), (1, 0)); sh = S_(t * 90) * keys(t, (.47, 0), (.49, 1), (.62, 0)); p.mv('root', 0, .08 * w - .55 * g, 0).mv('hips', 0, .08 * w, .10 * w - .14 * g + .02 * sh).rot('hips', x=-26 * w + 8 * g).rot('chest', x=-20 * w + 14 * g).rot('head', x=14 * w - 18 * g).rot('jaw', x=JW + 28 * max(w, g * .7)); p.ik(HL, 0, .22 * g).ik(HR, 0, .10 * g)
    for sd, m in (('L', 1), ('R', -1)):
        p.ik(leg('f', sd), m * (-.40 * w - .45 * g), .10 * w - .25 * g, 2.0 * w, -80 * w)
    lids(p, X, .1, .2, 22)


def cast(p, t):  # presses into the ground, crystals sing, rises
    c = keys(t, (0, 0), (.42, 1), (.54, 0)); b = keys(t, (.44, 0), (.55, 1), (.82, 1), (1, 0)); q = S_(t * 130) * (c * .8 + b * .5); plant(p); p.mv('hips', 0, 0, -.14 * c - .02 * b).rot('chest', x=16 * c - 10 * b + q).rot('head', x=16 * c - 20 * b, z=q).rot('jaw', x=JW + 30 * b); p.scl('chest', 1 + .05 * b + .008 * q); lids(p, X, .5 * c, .3, 18)


def hit(p, t):
    k = keys(t, (0, 0), (.14, 1), (.45, .35), (1, 0)); plant(p); p.mv('hips', 0, .08 * k, -.05 * k).rot('chest', x=-8 * k, z=10 * k).rot('neck', x=-8 * k).rot('head', x=-10 * k, z=16 * k, y=12 * k).rot('jaw', x=JW + 20 * k); lids(p, X, .9 * k, .6 * k, 0)


def guard(p, t):
    b = S_(t * TAU); p.ik(HL).ik(HR); p.mv('hips', 0, .06, -.14 + .01 * b).rot('spine', x=8).rot('chest', x=6).rot('head', x=20).rot('jaw', x=JW)
    for sd, m in (('L', 1), ('R', -1)):
        p.ik(leg('f', sd), m * -.50, -.42 - (m > 0) * .12, .82 + .08 * m + .01 * b, -40); 
    lids(p, X, .3, .2, 18)


def victory(p, t):
    s1 = S_(t * TAU); p.ik(HL, 0, 0, .10 * max(s1, 0)).ik(HR, 0, 0, .10 * max(-s1, 0)); p.mv('hips', -.06 * s1, .10, .10).rot('hips', x=-20, y=-5 * s1).rot('chest', x=-10).rot('head', x=0, y=8 * s1).rot('jaw', x=16 + 6 * abs(s1))
    for sd, m in (('L', 1), ('R', -1)):
        p.ik(leg('f', sd), m * .10, -.05, 1.75 + .16 * m * s1, -150)
    lids(p, X, .25, .7, 0)


def faint(p, t):
    f = keys(t, (.06, 0), (.34, 1)); k = keys(t, (.34, 0), (.64, 1)); b = keys(t, (.64, 0), (.70, 1), (.82, 0)); p.mv('hips', 0, -.05 * k, -.24 * f - .30 * k + .02 * b).rot('hips', x=6 * f + 18 * k).rot('spine', x=6 * k).rot('chest', x=10 * f + 14 * k).rot('neck', x=10 * k).rot('head', x=10 * f - 16 * k + 4 * b, y=10 * k, z=8 * k).rot('jaw', x=JW + 8 * k); p.ik(HL, .1 * f, -.06 * f).ik(HR, -.1 * f, -.06 * f).ik(FL, .30 * k, -.25 * k, 0, 0).ik(FR, -.30 * k, -.25 * k, 0, 0); lids(p, X, max(.4 * f, k), .6 * k, 0)


for n, d, f in (('idle-loop', 3.8, idle), ('idle2', 3.4, idle2), ('walk-loop', 1.3, walk), ('run-loop', .72, run), ('turn-loop', 1.1, turn), ('jump', 1.2, jump), ('attack', 1.35, attack), ('cast', 1.9, cast), ('hit', .7, hit), ('guard-loop', 2.4, guard), ('victory-loop', 1.4, victory), ('faint', 2, faint)):
    R.anim(n, d, f)
a.export()
shots(a, (0, -.1, 1.15), 3.6, [('idle-loop', .1, 35), ('idle-loop', 0, 0), ('idle-loop', 0, 140), ('walk-loop', .2, 60), ('attack', .36, 40), ('attack', .5, 60), ('guard-loop', 0, 20), ('faint', 1, 40)])
