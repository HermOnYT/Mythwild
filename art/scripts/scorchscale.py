"""Scorchscale, the kiln pangolin: evolved form of Cindle. Upright, all jaw and digging claws, furnace light in its belly."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

clear()
ARM = [(.30, -.24, 1.24), (.50, -.10, .93), (.45, -.46, .80), (.45, -.66, .70)]
LEG = [(.24, .16, .86), (.33, -.10, .54), (.30, .20, .20), (.30, -.10, .03)]
TAIL = [(0, .34, .86), (0, .64, .72), (0, .96, .54), (0, 1.28, .46), (0, 1.58, .56), (0, 1.80, .82), (0, 1.90, 1.08)]
EYE, LOOK, ER = (.175, -.655, 1.745), (.80, -.56, .10), .058
bones = {'root': ((0, 0, 0), (0, .2, 0), None), 'hips': ((0, .16, .92), (0, .02, 1.02), 'root'), 'spine': ((0, .02, 1.02), (0, -.12, 1.2), 'hips'), 'chest': ((0, -.12, 1.2), (0, -.28, 1.4), 'spine'),
         'neck': ((0, -.28, 1.4), (0, -.46, 1.58), 'chest'), 'head': ((0, -.46, 1.58), (0, -1.0, 1.62), 'neck'), 'jaw': ((0, -.50, 1.50), (0, -.92, 1.34), 'head')}
TB = [f'tail{i}' for i in range(1, 7)]
for i, n in enumerate(TB):
    bones[n] = (TAIL[i], TAIL[i + 1], TB[i - 1] if i else 'hips')
bones |= quad_legs(ARM, LEG) | lid_bones(EYE, ER)
HIDE, BELLY, SKIN = '#8a4f38', '#e8b27c', '#5a3532'
s = Sculpt(.0088, .12)
s.ball((0, .16, .90), (.29, .32, .28), 'hips', HIDE); s.ball((0, -.02, 1.05), (.29, .28, .29), 'spine', HIDE); s.ball((0, -.18, 1.25), (.33, .27, .28), 'chest', HIDE)
s.mirror('ball', (.15, -.36, 1.27), (.15, .10, .13), bone='chest', color=BELLY, k=.08)
s.limb((0, -.24, 1.36), (0, -.48, 1.60), .23, .20, 'neck', HIDE)
s.ball((0, -.56, 1.66), (.215, .22, .17), 'head', HIDE); s.limb((0, -.62, 1.66), (0, -.98, 1.605), .165, .098, 'head', '#a5624a', k=.08)
s.mirror('limb', (.13, -.58, 1.78), (.10, -.84, 1.715), .055, .03, bone='head', color=SKIN, k=.05)
s.mirror('ball', (.055, -1.06, 1.665), .022, bone='head', op='carve', k=.02)
s.limb((0, -.52, 1.45), (0, -.92, 1.325), .145, .082, 'jaw', BELLY, k=.035)
s.mirror('ball', (.13, -.52, 1.50), (.07, .10, .10), bone='jaw', color=HIDE, k=.05)
s.limb((0, -.60, 1.545), (0, -.99, 1.455), .085, .05, 'jaw', op='carve', k=.03)
s.limb((0, -.56, 1.475), (0, -.86, 1.395), .055, .036, 'jaw', '#c2394a', k=.015)
s.mirror('ball', EYE, ER * 1.1, bone='head', op='carve', k=.02)
s.mirror('limb', ARM[0], ARM[1], .15, .10, bone='fU.L', color=HIDE, k=.1); s.mirror('ball', (.40, -.19, 1.12), (.10, .12, .16), bone='fU.L', color=HIDE)
s.mirror('limb', ARM[1], ARM[2], .105, .10, bone='fL.L', color=SKIN, k=.05); s.mirror('ball', (.47, -.27, .90), (.10, .16, .09), bone='fL.L', color=SKIN, k=.06)
s.mirror('ball', (.45, -.52, .775), (.11, .11, .075), bone='fF.L', color=SKIN, k=.04)
s.mirror('limb', LEG[0], LEG[1], .20, .13, bone='hU.L', color=HIDE, k=.1); s.mirror('ball', (.28, .06, .74), (.15, .19, .20), bone='hU.L', color=HIDE)
s.mirror('limb', LEG[1], LEG[2], .115, .07, bone='hL.L', color=SKIN, k=.05); s.mirror('ball', (.32, .06, .42), (.085, .10, .12), bone='hL.L', color=SKIN, k=.05)
s.mirror('limb', LEG[2], (.30, 0, .07), .072, .075, bone='hF.L', color=SKIN, k=.04); s.mirror('ball', (.30, -.05, .062), (.12, .15, .062), bone='hF.L', color=SKIN, k=.05)
for q in (-1, 0, 1):
    s.mirror('limb', (.30 + q * .06, -.10, .05), (.30 + q * .085, -.20 + abs(q) * .03, .042), .05, .04, bone='hF.L', color=SKIN, k=.02)
    s.mirror('limb', (.45 + q * .055, -.56, .775), (.45 + q * .075, -.66 + abs(q) * .02, .745), .042, .036, bone='fF.L', color=SKIN, k=.02)
s.tube(TAIL, [.25, .20, .155, .115, .085, .06, .045], TB, HIDE)
s.build()
a = Asset('scorchscale', s, bones, tris=15000, soft=.055, csoft=.03)


def furnace(P, N):
    """Glowing gaps between belly plates."""
    f = P[:, 2] + P[:, 1] * .25; k = sstep(.35, .75, -N[:, 1]) * (np.abs(P[:, 0]) < .30) * sstep(.70, .78, P[:, 2]) * sstep(1.42, 1.32, P[:, 2]) * (P[:, 1] > -.52)
    w = np.abs(((f * 9 + .35 * np.abs(P[:, 0]) * 9 * .35) % 1) - .5); return k, sstep(.40, .47, w + .03 * noise(P * 14))


def paint(P, N, C):
    k, g = furnace(P, N); C = mix(C, lin(BELLY), k * .85); C = mix(C, lin('#ff7a1c'), k * g)
    f1, f2, cid = worley(P * 17); C = C * (1 - .12 * (1 - sstep(0, .22, f2 - f1)) * (1 - k))[:, None] * (.96 + .08 * cid)[:, None]
    mouth = sstep(.02, -.01, np.abs(P[:, 2] - (1.50 + (P[:, 1] + .5) * .12)) - .075) * (P[:, 1] < -.50) * (np.abs(P[:, 0]) < .135) * sstep(.75, .3, np.abs(N[:, 0]))
    inner = mouth * (np.abs(N[:, 2]) > .3); C = mix(C, lin('#7a1626') * 1.1, inner * .92)
    C = mix(C, lin('#2a1a20'), sstep(.75, .55, P[:, 2]) * sstep(-.35, -.2, P[:, 1]) * (np.abs(P[:, 0]) > .15) * .4)
    return C, np.where(inner > .5, .22, .6), k * g


a.sculpt(lambda P, N: 0.0015 * sstep(.03, .22, (lambda w: w[1] - w[0])(worley(P * 17))) - .012 * (lambda t: t[0] * t[1])(furnace(P, N)) + .008 * fbm(P * 5), paint)
pt = a.parts
eyes(a, EYE, LOOK, ER, iris='#ffd23a', iris2='#ff5a10', pupil_r=.55, slit=.28, iris_r=.86, lid_col='#4a2a2c', emit=.5, lidded=.45, sclera='#3a1a14')
CORE = spline([(0, -.80, 1.66), (0, -.62, 1.64), (0, -.44, 1.52), (0, -.24, 1.32), (0, -.04, 1.10), (0, .16, .92)] + TAIL, 26); TAN = unit(np.gradient(CORE, axis=0)); sx = A(1, 0, 0)
for i in range(25):
    f = i / 24; c, t = CORE[i], TAN[i]; up = np.cross(t, sx); up = -up if np.dot(up, A(0, .6, 1)) < 0 and i < 22 else up
    if i >= 22:
        up = np.cross(t, sx) * np.sign(np.dot(np.cross(t, sx), up0)); 
    up0 = up; w = keys(f, (0, .09), (.12, .16), (.3, .27), (.5, .27), (.75, .17), (1, .08)); wide = keys(f, (0, 25), (.12, 55), (.25, 88), (.45, 98), (.6, 115), (1, 130)); n = max(2, int(round(keys(f, (0, 2), (.14, 4), (.3, 6), (.5, 6), (.8, 5), (1, 3))))); st = .5 if i % 2 else 0
    for j in range(n + (1 if st == 0 else 0)):
        ph = math.radians(-wide + 2 * wide * (j + st) / n); d = up * C_(ph) + sx * S_(ph); p, nn = s.ray(c, d, .9); mid = C_(ph) ** 2
        if p[1] < -.60 and abs(p[0]) > .12:
            continue
        pt.plate(p - t * w * .3 - nn * .01, t + nn * (.35 + .35 * mid), nn, w * (1.35 + .45 * mid), w * 1.08, a.at(p), '#1d1722', '#4a2530', edge='#ff6a1a', edge_emit=.95, thick=.24, curl=.16 + .1 * mid, point=.7, wmax=.45, rough=.4)
for m, sd in ((1, 'L'), (-1, 'R')):
    for k in range(5):  # forearm guards
        c = mix(A(ARM[1]), A(ARM[2]), .1 + .2 * k) * A(m, 1, 1)
        for ph in (-50, 0, 50):
            d = A(m * C_(math.radians(ph)), 0, .0) * 1 + A(0, 0, S_(math.radians(ph)) + .35); p, nn = s.ray(c, d, .3); t = unit(A(ARM[1]) - A(ARM[2])) * A(m, 1, 1)
            pt.plate(p - t * .05, t + nn * .45, nn, .17, .12, 'fL.' + sd, '#1d1722', '#4a2530', edge='#ff6a1a', edge_emit=.8, thick=.25, point=.7)
    for q in (-1, 0, 1):
        x = m * (.45 + q * .075); y = -.68 + abs(q) * .02; pt.horn([(x, y, .75), (x + m * q * .012, y - .12, .735), (x + m * q * .015, y - .23, .64), (x, y - .27, .53)], [.036, .034, .022, .002], 'fF.' + sd, '#2b2026', '#d8b48c', n=14, sides=10, rings=5, ringdepth=.06, rough=.3)
        x = m * (.30 + q * .085); y = -.21 + abs(q) * .03; pt.horn([(x, y, .05), (x, y - .06, .05), (x, y - .10, .008)], [.03, .024, .002], 'hF.' + sd, '#2b2026', '#c9a27c', n=8, sides=8, rough=.3)
    for i in range(7):  # teeth
        f = i / 6; y = -.66 - .36 * f; x = m * (.128 - .062 * f ** 1.6); h = .085 if i in (4,) else .05 - .006 * abs(i - 3)
        pt.horn([(x, y, 1.575 - .01 * f), (x * .98, y - .004, 1.575 - h)], [.017, .001], 'head', '#efe0bd', '#fff8e4', n=5, sides=7, rough=.2)
        y = -.62 - .33 * f; x = m * (.105 - .05 * f ** 1.6); z = 1.468 - .105 * f; h = .08 if i == 5 else .042
        pt.horn([(x, y, z - .01), (x, y - .01, z + h)], [.016, .001], 'jaw', '#efe0bd', '#fff8e4', n=5, sides=7, rough=.2)
    pt.horn([(m * .13, -.52, 1.79), (m * .20, -.36, 1.90), (m * .24, -.16, 1.93)], [.05, .036, .003], 'head', '#2b2026', '#ff7a2a', n=14, sides=10, rings=5, tip_emit=.6)
tip = A(TAIL[-1])
for k in range(16):
    an = k * 2.4; r = .05 if k else 0; h = .62 - .022 * k; o = A(C_(an), S_(an), 0) * r
    pt.horn([tip + o * .5 - A(0, 0, .04), tip + o * 2.2 + A(0, .04, h * .3), tip + o * 1.8 + A(0, .10 * S_(an) + .06, h * .65), tip + o * .4 + A(0, .02 + .05 * C_(an), h)], [.04, .085, .05, .002], 'tail6', '#ff4a08', '#ffdf6a', n=14, sides=9, emit=.75, tip_emit=1.0)
a.build()
R = Rig(a.arm, exaggerate={'head': 1.22, 'fF.L': 1.2, 'fF.R': 1.2, 'hF.L': 1.15, 'hF.R': 1.15}); X = a.eye_axes; HL, HR, FL, FR = leg('h', 'L'), leg('h', 'R'), leg('f', 'L'), leg('f', 'R')


def feet(p):
    p.ik(HL).ik(HR)


def idle(p, t):
    s1 = S_(t * TAU); feet(p); p.mv('hips', .012 * S_(t * TAU), 0, .018 * s1 - .02).rot('spine', x=2 * s1).rot('chest', x=2.5 * S_(t * TAU - .5)).rot('neck', x=-2 * s1, z=5 * S_(t * TAU + 1)).rot('head', z=5 * S_(t * TAU + .6), x=2 * S_(t * 2 * TAU)); p.lr('fU', x=4 * S_(t * TAU - .8), y=-3 * s1).lr('fF', x=10 + 6 * S_(t * TAU)); p.rot('jaw', x=-11 + 3 * s1); p.wave(TB, 6, t * TAU, .6, 'z', 1.7); lids(p, X, blink(t, .55) * .8, .1, 14)


def idle2(p, t):  # rakes the ground, then roars at the sky
    feet(p); c = keys(t, (0, 0), (.12, 1), (.42, 1), (.52, 0)); r = keys(t, (.45, 0), (.58, 1), (.86, 1), (1, 0)); q = S_(t * 70) * r
    p.mv('hips', 0, 0, -.12 * c + .02 * r - .01).rot('hips', x=16 * c - 8 * r).rot('chest', x=12 * c - 12 * r + q * .6).rot('neck', x=-10 * c - 18 * r).rot('head', x=-12 * r + q, z=4 * S_(t * 20) * r)
    p.rot('fU.L', x=-50 * max(S_(t * TAU * 4), 0) * c - 10 * c, y=-24 * r).rot('fU.R', x=-50 * max(-S_(t * TAU * 4), 0) * c - 10 * c, y=24 * r); p.rot('jaw', x=-11 + 26 * r + q); p.wave(TB, 10, t * TAU * 2, .5, 'z', 1.4); p.scl('tail6', 1 + .35 * r); lids(p, X, .3 * r, .3 * r, 20)


def walk(p, t):
    gait(p, t, [(HL, 0), (HR, .5)], .62, .17, .6, toe=24); s1 = S_(t * TAU); c1 = C_(t * TAU); p.mv('hips', .03 * s1, 0, .03 * S_(2 * t * TAU) - .04).rot('hips', y=4 * s1, z=8 * c1).rot('spine', z=-6 * c1).rot('chest', z=-6 * c1, x=2 * S_(2 * t * TAU)).rot('head', z=5 * c1, x=-2 * S_(2 * t * TAU + .5)); p.rot('fU.L', x=-16 * c1).rot('fU.R', x=16 * c1).rot('jaw', x=-11); p.wave(TB, 7, t * TAU + 1, .6, 'z', 1.6); lids(p, X, 0, .1, 12)


def run(p, t):
    gait(p, t, [(HL, 0), (HR, .5)], 1.15, .30, .42, toe=38); c1 = C_(t * TAU); p.mv('hips', 0, 0, .07 * S_(2 * t * TAU + .6) - .04).rot('hips', x=18, z=10 * c1).rot('chest', z=-14 * c1, x=4).rot('neck', x=-12).rot('head', x=-8 + 3 * S_(2 * t * TAU)); p.rot('fU.L', x=30 - 20 * c1).rot('fU.R', x=30 + 20 * c1).rot('jaw', x=-4 + 4 * c1); p.wave(TB, 7, 2 * t * TAU, .5, 'x', 1.3, off=-4); lids(p, X, .12, .2, 18)


def turn(p, t):
    gait(p, t, [(HL, 0), (HR, .5)], .16, .12); p.mv('hips', 0, 0, -.03).rot('chest', z=12).rot('neck', z=12).rot('head', z=12).rot('jaw', x=-11); p.wave(TB, 5, t * TAU, .6, 'z', 1.3, off=-7); lids(p, X, 0, .1, 12)


def jump(p, t):
    h = keys(t, (.24, 0), (.52, 1), (.80, 0)); c = keys(t, (0, 0), (.2, 1), (.32, -.3), (.78, 0), (.87, .9), (1, 0)); p.mv('hips', 0, 0, .8 * h - .2 * c).rot('hips', x=14 * c - 6 * h); p.ik(HL, 0, .10 * h, .85 * h, 30 * h).ik(HR, 0, -.06 * h, .82 * h, 30 * h); p.lr('fU', x=-20 * h + 25 * c, y=-20 * h).rot('jaw', x=-11 + 14 * h); p.wave(TB, -12 * h, PI / 2, 0, 'x'); lids(p, X, 0, .1, 14)


def attack(p, t):  # winds back, overhead rake into a bite
    w = keys(t, (0, 0), (.3, 1), (.44, 0)); g = keys(t, (.3, 0), (.45, 1), (.62, .9), (1, 0)); p.mv('root', 0, .12 * w - .75 * g, 0); p.mv('hips', 0, 0, -.06 * w - .08 * g).rot('hips', x=-12 * w + 14 * g).rot('chest', x=-14 * w + 18 * g, z=-16 * w + 14 * g).rot('neck', x=-10 * w - 4 * g).rot('head', x=-10 * w - 14 * g)
    p.ik(HL, 0, -.20 * g).ik(HR, 0, .22 * g, 0, 18 * g); p.rot('fU.R', x=-95 * w + 30 * g, y=30 * w).rot('fL.R', x=-30 * w + 10 * g).rot('fU.L', x=-60 * w + 40 * g, y=-20 * w).rot('fF.R', x=30 * g).rot('fF.L', x=30 * g); b = keys(t, (.1, 0), (.38, 1), (.5, 0)); p.rot('jaw', x=-11 + 34 * b); p.wave(TB, 12, t * TAU, .5, 'z', 1.4); lids(p, X, .12, .3, 24)


def cast(p, t):  # inhales until the belly shines, then the kiln opens
    c = keys(t, (0, 0), (.42, 1), (.52, 0)); b = keys(t, (.42, 0), (.53, 1), (.84, 1), (1, 0)); q = S_(t * 120) * b; feet(p); p.mv('hips', 0, .06 * c - .08 * b, -.04 * c - .07 * b).rot('spine', x=-10 * c + 8 * b).rot('chest', x=-16 * c + 12 * b + q * .5).rot('neck', x=-16 * c + 8 * b).rot('head', x=-6 * c - 4 * b + q * .7); p.scl('chest', 1 + .06 * c); p.lr('fU', x=20 * c - 14 * b, y=-26 * c - 30 * b); p.rot('jaw', x=-13 * c - 11 * (1 - b) * (1 - c) + 24 * b + q); p.wave(TB, 9 * b, t * TAU * 2, .5); p.scl('tail6', 1 + .8 * max(c, b)); lids(p, X, .35 * c, .3, 22)


def hit(p, t):
    k = keys(t, (0, 0), (.14, 1), (.45, .35), (1, 0)); p.ik(HL, 0, .05 * k).ik(HR, 0, .16 * k); p.mv('hips', 0, .14 * k, -.06 * k).rot('chest', x=-14 * k, z=12 * k).rot('neck', x=-12 * k, y=10 * k).rot('head', x=-12 * k, z=18 * k).rot('jaw', x=-11 + 20 * k); p.lr('fU', x=-20 * k, y=-18 * k); p.wave(TB, 10 * k, 2, .5); lids(p, X, .85 * k, .7 * k, 8)


def guard(p, t):  # curls the armoured back forward, claws crossed
    b = S_(t * TAU); feet(p); p.mv('hips', 0, .06, -.20 + .012 * b).rot('hips', x=20).rot('chest', x=26 + b).rot('neck', x=26).rot('head', x=18).rot('jaw', x=-13); p.rot('fU.L', x=-62, z=-30).rot('fU.R', x=-62, z=30).lr('fL', x=-24); p.wave(TB, -9, PI / 2, 0, 'x'); lids(p, X, .3, .3, 24)


def victory(p, t):  # stamping, chest out, bellowing sparks
    s1 = S_(t * TAU); p.ik(HL, 0, 0, .14 * max(s1, 0)).ik(HR, 0, 0, .14 * max(-s1, 0)); p.mv('hips', -.05 * s1, 0, .03 * abs(s1) - .02).rot('hips', y=-5 * s1).rot('chest', x=-14).rot('neck', x=-14).rot('head', x=-14, y=6 * s1).rot('jaw', x=8 + 6 * abs(s1)); p.lr('fU', x=-40 - 16 * abs(s1), y=-34).lr('fL', x=-26); p.wave(TB, 12, t * TAU, .5, 'z', 1.4); p.scl('tail6', 1.25); lids(p, X, .3, .5, 6)


def faint(p, t):
    k = keys(t, (.08, 0), (.35, .35), (.62, 1)); b = keys(t, (.62, 0), (.7, 1), (.82, 0)); p.mv('hips', 0, -.05 * k, -.62 * k + .04 * b).rot('hips', x=34 * k, y=10 * k).rot('spine', x=8 * k).rot('chest', x=10 * k).rot('neck', x=14 * k, z=12 * k).rot('head', x=-24 * k + 5 * b, y=18 * k).rot('jaw', x=-11 + 6 * k); p.ik(HL, .10 * k, -.12 * k).ik(HR, -.10 * k, .02 * k); p.rot('fU.L', x=-34 * k, y=-30 * k).rot('fU.R', x=-40 * k, y=30 * k); p.wave(TB, 6 * k, 1, .4); p.scl('tail6', 1 - .6 * k); lids(p, X, k, .6 * k, 0)


for n, d, f in (('idle-loop', 3.4, idle), ('idle2', 3.2, idle2), ('walk-loop', 1.05, walk), ('run-loop', .62, run), ('turn-loop', .9, turn), ('jump', 1.1, jump), ('attack', 1.1, attack), ('cast', 1.8, cast), ('hit', .65, hit), ('guard-loop', 2, guard), ('victory-loop', 1.3, victory), ('faint', 1.7, faint)):
    R.anim(n, d, f)
a.export()
shots(a, (0, .3, 1.05), 3.1, [(None, 0, 35), ('idle-loop', .1, 0), ('idle-loop', 0, 100), ('idle2', .7, 40), ('walk-loop', .2, 70), ('run-loop', .2, 80), ('attack', .28, 50), ('attack', .45, 50), ('cast', .6, 40), ('guard-loop', 0, 40), ('victory-loop', .25, 20), ('faint', 1, 50)])
