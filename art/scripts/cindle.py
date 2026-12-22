"""Cindle, the ember pangolin: starter. Round, curious, always slightly on fire."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

clear()
FRONT = [(.085, -.10, .19), (.105, -.075, .105), (.10, -.10, .035), (.10, -.16, .02)]
HIND = [(.09, .15, .19), (.115, .115, .11), (.11, .165, .035), (.11, .10, .02)]
TAIL = [(0, .20, .235), (0, .34, .20), (0, .47, .165), (0, .59, .19), (0, .68, .27), (0, .715, .36)]
EYE, LOOK, ER = (.080, -.388, .372), (.34, -.93, .10), .050
bones = {'root': ((0, 0, 0), (0, .1, 0), None), 'hips': ((0, .10, .23), (0, .20, .23), 'root'), 'spine': ((0, .09, .235), (0, -.02, .24), 'hips'), 'chest': ((0, -.02, .24), (0, -.14, .26), 'spine'),
         'neck': ((0, -.14, .26), (0, -.21, .31), 'chest'), 'head': ((0, -.21, .31), (0, -.42, .33), 'neck'), 'jaw': ((0, -.27, .275), (0, -.44, .255), 'head'),
         'ear.L': ((.10, -.25, .42), (.15, -.23, .50), 'head'), 'ear.R': ((-.10, -.25, .42), (-.15, -.23, .50), 'head')}
TB = [f'tail{i}' for i in range(1, 6)]
for i, n in enumerate(TB):
    bones[n] = (TAIL[i], TAIL[i + 1], TB[i - 1] if i else 'hips')
bones |= quad_legs(FRONT, HIND) | lid_bones(EYE, ER)

HIDE, BELLY, PAW = '#b9845c', '#f3dcb4', '#7d5440'
s = Sculpt(.0032, .05)
s.ball((0, .08, .225), (.142, .17, .135), 'hips', HIDE)
s.ball((0, -.03, .23), (.138, .15, .135), 'spine', HIDE)
s.ball((0, -.10, .235), (.122, .11, .125), 'chest', HIDE)
s.limb((0, -.12, .26), (0, -.24, .32), .10, .11, 'neck', HIDE)
s.ball((0, -.29, .352), (.155, .145, .140), 'head', HIDE)
s.ball((0, -.385, .315), (.082, .075, .055), 'head', '#d6a77a', k=.05)
s.limb((0, -.40, .312), (0, -.452, .305), .056, .040, 'head', '#d6a77a', k=.03)
s.ball((0, -.492, .322), (.026, .018, .019), 'head', '#2a1a1e', k=.008)
s.mirror('ball', (.085, -.33, .30), (.045, .05, .04), bone='head', color='#e2b688', k=.04)
s.limb((0, -.30, .262), (0, -.43, .258), .055, .030, 'jaw', BELLY, k=.018)
s.mirror('ball', EYE, ER * 1.12, bone='head', op='carve', k=.012)
s.mirror('ball', (.118, -.245, .455), (.042, .018, .05), bone='ear.L', color='#8d5a44', rot=(0, 28, 25), k=.02)
s.mirror('ball', (.125, -.262, .458), (.024, .014, .032), bone='ear.L', op='carve', rot=(0, 28, 25), k=.01)
for J, t, r in ((FRONT, 'f', (.062, .05, .046)), (HIND, 'h', (.078, .055, .046))):
    s.mirror('limb', J[0], J[1], r[0], r[1], bone=t + 'U.L', color=HIDE, k=.04)
    s.mirror('limb', J[1], J[2], r[1], r[2], bone=t + 'L.L', color=PAW, k=.025)
    x, y, z = J[2]
    s.mirror('ball', (x, y - .025, .034), (.05, .06, .036), bone=t + 'F.L', color=PAW, k=.02)
    for a in (-1, 0, 1):
        s.mirror('ball', (x + a * .028, y - .075 + abs(a) * .012, .026), (.019, .026, .022), bone=t + 'F.L', color=PAW, k=.01)
s.tube(TAIL, [.105, .085, .066, .05, .034, .02], TB, HIDE)
s.build()

a = Asset('cindle', s, bones, tris=11000, soft=.022, csoft=.012)


def paint(P, N, C):
    belly = sstep(.15, -.55, N[:, 2]) * sstep(-.40, -.2, P[:, 1]) * sstep(.10, .14, P[:, 2])
    C = mix(C, lin(BELLY), belly * .9)
    mask = np.exp(-(((np.abs(P[:, 0]) - .10) / .038) ** 2 + ((P[:, 2] - .372) / .05) ** 2)) * sstep(-.30, -.36, P[:, 1])
    C = mix(C, lin('#4b2a2c'), mask * .85)
    f1, f2, cid = worley(P * 70)
    C = C * (1 - (.05 * sstep(-.18, -.05, P[:, 1])) * (1 - sstep(0, .25, f2 - f1)))[:, None]
    m = sstep(-.30, -.42, P[:, 1]) * np.exp(-((P[:, 2] - (.283 + .06 * np.abs(P[:, 0]))) / .006) ** 2)
    C = mix(C, lin('#3a1a1c'), m * .85)
    ear = sstep(.02, .0, np.linalg.norm((np.abs(P) - A(.122, .27, .458)) / A(.9, .8, 1.3), axis=1) - .012)
    C = mix(C, lin('#e88a6a'), ear * .8)
    r = np.where(P[:, 1] < -.478, .2, .68)
    return C, r, np.zeros(len(P))


a.sculpt(lambda P, N: 0.0 * sstep(.05, .25, (lambda w: w[1] - w[0])(worley(P * 70))) + .003 * fbm(P * 14), paint)
pt = a.parts
eyes(a, EYE, LOOK, ER, iris='#ffb02e', iris2='#ff5a1a', iris_r=.80, pupil_r=.46, slit=.8, lid_col='#6b4038', emit=.25)

# overlapping scales from brow to tail tip
CORE = spline([(0, -.385, .36), (0, -.29, .34), (0, -.18, .29), (0, -.05, .235), (0, .10, .23), (0, .22, .225)] + TAIL[1:], 25)
TAN = unit(np.gradient(CORE, axis=0))
for i in range(24):
    f = i / 23; c, t = CORE[i], TAN[i]; side = A(1, 0, 0); up = unit(np.cross(side, t) * -1); up = up if up[2] > 0 or i > 20 else -up
    wide = keys(f, (0, 30), (.12, 62), (.3, 98), (.5, 104), (.62, 100), (.8, 125), (1, 130)); w = keys(f, (0, .05), (.15, .075), (.4, .105), (.55, .10), (.75, .072), (1, .03))
    n = max(2, int(round(keys(f, (0, 2), (.15, 4), (.4, 7), (.6, 6), (.8, 5), (1, 3))))); st = .5 if i % 2 else 0
    for j in range(n + (1 if st == 0 else 0)):
        ph = math.radians(-wide + 2 * wide * (j + st) / n); d = up * C_(ph) + side * S_(ph); p, nn = s.ray(c, d, .4)
        if abs(p[0]) > .055 and p[1] < -.33:
            continue
        pt.plate(p - t * w * .25 - nn * .004, t + nn * .30, nn, w * 1.45, w * 1.12, a.at(p), '#241c28', '#58333a', edge='#ff8126', edge_emit=.85, thick=.22, curl=.12, point=.45, wmax=.5, rough=.42)

# claws, flame tail
for J, t in ((FRONT, 'f'), (HIND, 'h')):
    for m, sd in ((1, 'L'), (-1, 'R')):
        for k in (-1, 0, 1):
            x, y = m * J[2][0] + k * .028, J[2][1] - .092 + abs(k) * .012
            pt.horn([(x, y, .030), (x, y - .022, .028), (x, y - .038, .010)], [.0105, .008, .001], t + 'F.' + sd, '#3b2b30', '#c9a68c', n=7, sides=8, rough=.3)
tip = A(TAIL[-1])
for k in range(9):
    an = k * 2.4; r = .02 if k else 0; o = A(C_(an) * r, S_(an) * r, 0); h = .20 - .012 * k
    pt.horn([tip + o * .6, tip + o * 1.6 + A(0, .012, h * .35), tip + o * 1.1 + A(0, .03 * S_(an), h * .7), tip + o * .3 + A(0, .02, h)], [.018, .036 - .001 * k, .02, .001], 'tail5', '#ff5a10', '#ffe27a', n=12, sides=9, emit=.75, tip_emit=1.0)
a.build()

R = Rig(a.arm, exaggerate={'head': 1.16, 'tail5': 1.2}); X = a.eye_axes; EARS = ('ear',)


def base(p, t, br=1, tail=10, bob=.006):
    s1 = S_(t * TAU); p.mv('hips', 0, 0, bob * s1 * br - .004); p.rot('chest', x=1.5 * s1 * br).rot('head', x=-1.5 * S_(t * TAU + .6)); p.wave(TB, tail, t * TAU, .7, 'z', 1.5); p.lr('ear', y=4 * S_(t * TAU + 1))


def plant(p, **kw):
    for c in ALL4:
        p.ik(c, **kw)


def idle(p, t):
    base(p, t * 2); plant(p); p.rot('head', z=9 * S_(t * TAU), y=4 * S_(t * TAU + .5)); lids(p, X, max(blink(t, .3), blink(t, .72), blink(t, .78)) + .04, .05)


def idle2(p, t):  # sniffs at the ground, sneezes a spark, looks surprised at itself
    base(p, t * 2, tail=6); plant(p); dn = keys(t, (0, 0), (.15, 1), (.45, 1), (.55, -.35), (.62, -.4), (.66, 1.1), (.72, .2), (1, 0)); p.rot('neck', x=26 * dn).rot('head', x=16 * dn + (3 * S_(t * 90) if .15 < t < .45 else 0)); p.mv('hips', 0, 0, -.02 * max(dn, 0))
    p.rot('jaw', x=keys(t, (.45, 0), (.6, 14), (.65, 30), (.72, 0))); sq = keys(t, (.45, .1), (.6, .8), (.68, 1), (.74, 0), (1, 0)); lids(p, X, sq, sq * .5, -10 * keys(t, (.7, 0), (.78, 1), (1, 0))); p.lr('ear', x=keys(t, (.6, 0), (.67, 40), (.8, -10), (1, 0)))


def walk(p, t):
    gait(p, t, [(leg('h', 'L'), 0), (leg('f', 'L'), .25), (leg('h', 'R'), .5), (leg('f', 'R'), .75)], .15, .045)
    s1 = S_(t * TAU); p.mv('hips', .008 * s1, 0, .007 * S_(t * 2 * TAU)).rot('hips', y=4 * s1, z=6 * s1).rot('chest', z=-9 * s1, y=-3 * s1).rot('head', z=5 * s1, x=3 * S_(t * 2 * TAU)); p.wave(TB, 9, t * TAU, .8, 'z', 1.6); p.lr('ear', y=5 * S_(t * 2 * TAU)); lids(p, X, .05, .05)


def run(p, t):  # bounding gallop
    gait(p, t, [(leg('h', 'L'), 0), (leg('h', 'R'), .08), (leg('f', 'L'), .5), (leg('f', 'R'), .58)], .27, .07, .42, toe=30)
    s1 = S_(t * TAU); p.mv('hips', 0, 0, .025 * S_(t * TAU + 1.2) + .01).rot('hips', x=9 * s1).rot('spine', x=-10 * s1).rot('chest', x=-8 * s1).rot('neck', x=6 * s1).rot('head', x=5 * s1 - 4); p.wave(TB, 10, t * TAU, .6, 'x', 1.3); p.lr('ear', x=28 + 10 * s1); lids(p, X, .12, .15, 10)


def turn(p, t):
    gait(p, t, [(leg('h', 'L'), 0), (leg('f', 'L'), .5), (leg('h', 'R'), .5), (leg('f', 'R'), 0)], .06, .035); p.rot('chest', z=12).rot('neck', z=10).rot('head', z=12); p.wave(TB, 6, t * TAU, .7, 'z', 1.4, off=-7); lids(p, X, .05, .05)


def jump(p, t):
    h = keys(t, (.2, 0), (.5, 1), (.8, 0)); c = keys(t, (0, 0), (.18, 1), (.3, -.3), (.78, 0), (.86, .8), (1, 0)); p.mv('hips', 0, 0, .28 * h - .05 * c).rot('hips', x=keys(t, (.15, 0), (.32, -16), (.7, 12), (.86, 0)))
    for ch in ALL4:
        p.ik(ch, 0, (.05 if ch[0][0] == 'f' else -.02) * -h, .30 * h, 25 * h)
    p.wave(TB, 18 * h, 1, .2, 'x', 1.2); p.lr('ear', x=30 * h); lids(p, X, .05 + .3 * max(c, 0), .1)


def attack(p, t):  # rears, then lunges into a claw rake
    w = keys(t, (0, 0), (.28, 1), (.42, 0), (1, 0)); g = keys(t, (.28, 0), (.44, 1), (.58, .9), (1, 0)); p.mv('root', 0, .06 * w - .30 * g, 0).mv('hips', 0, 0, -.03 * w + .02 * g).rot('hips', x=-20 * w + 8 * g).rot('chest', x=-14 * w + 12 * g).rot('head', x=10 * w - 14 * g)
    for ch in LEGS2:
        p.ik(ch, 0, .05 * g)
    for s_, o in (('L', 0), ('R', .06)):
        k = keys(t, (0, 0), (.28, 1), (.40 + o, 0), (1, 0)); q = keys(t, (.3, 0), (.42 + o, 1), (.6, 0)); p.ik(leg('f', s_), 0, -.05 * k - .10 * q, .17 * k + .05 * q, -30 * k + 40 * q)
    p.rot('jaw', x=26 * keys(t, (.2, 0), (.42, 1), (.6, .6), (.8, 0))); lids(p, X, .18, .25, 22); p.wave(TB, 14, t * TAU, .5, 'x', 1.2)


def cast(p, t):  # hunches, tail flame flares, breath rolls out
    c = keys(t, (0, 0), (.4, 1), (.5, 0), (1, 0)); b = keys(t, (.42, 0), (.52, 1), (.8, 1), (1, 0)); sh = S_(t * 160) * (c + b) * .6; plant(p); p.mv('hips', 0, .03 * c - .03 * b, -.045 * c + .01 * b).rot('chest', x=8 * c - 10 * b + sh).rot('neck', x=22 * c - 12 * b).rot('head', x=10 * c - 8 * b + sh, z=8 * S_(t * 9) * b)
    p.rot('jaw', x=40 * b); p.scl('tail5', 1 + .7 * c + .5 * b); p.wave(TB, -14 * (c + b * .6), PI / 2, .0, 'x', 1.1); lids(p, X, .5 * c + .15 * b, .3, 20 * b); p.lr('ear', x=30 * b)


def hit(p, t):
    k = keys(t, (0, 0), (.14, 1), (.4, .4), (1, 0)); plant(p); p.mv('hips', .01 * S_(t * 70) * k, .06 * k, -.03 * k).rot('chest', x=-10 * k, z=10 * k).rot('head', x=-20 * k, z=16 * k, y=10 * k).rot('jaw', x=18 * k); p.wave(TB, 20 * k, 2, .5); lids(p, X, k, .8 * k, -14 * k); p.lr('ear', x=40 * k)


def guard(p, t):  # tucks into its own armour
    k = .92 + .08 * S_(t * TAU); p.mv('hips', 0, 0, -.075 * k); plant(p); p.rot('chest', x=20 * k).rot('neck', x=40 * k).rot('head', x=36 * k); p.wave(TB, 26 * k, -PI / 2, 0, 'x', 1.0); lids(p, X, .45, .4, 18); p.lr('ear', x=50)


def victory(p, t):  # happy hops with a full tail wag
    h = abs(S_(t * TAU)); p.mv('hips', 0, 0, .10 * h - .012).rot('hips', y=5 * S_(t * TAU))
    for c in ALL4:
        p.ik(c, 0, 0, .11 * max(h - .15, 0), 20 * h)
    p.rot('head', x=-16, y=12 * S_(t * TAU)).rot('jaw', x=14 + 6 * h); p.wave(TB, 24, t * 2 * TAU, .5, 'z', 1.3); lids(p, X, .30, .95, -8); p.lr('ear', y=14 * h)


def faint(p, t):
    k = keys(t, (.1, 0), (.6, 1)); b = keys(t, (.6, 0), (.7, 1), (.82, 0)); p.mv('hips', .05 * k, 0, -.105 * k + .015 * b).rot('hips', y=66 * k)
    for ch in ALL4:
        p.ik(ch, .06 * k * (1 if ch[0][-1] == 'L' else 2.0), (-.04 if ch[0][0] == 'f' else .04) * k, (.02 if ch[0][-1] == 'L' else .15) * k, 40 * k)
    p.rot('head', x=14 * k, y=14 * k).rot('jaw', x=10 * k); p.wave(TB, 10 * k, 1, .3); p.scl('tail5', 1 - .55 * k); lids(p, X, k, .7 * k, -10 * k); p.lr('ear', x=30 * k)


for n, d, f in (('idle-loop', 4, idle), ('idle2', 3.4, idle2), ('walk-loop', .72, walk), ('run-loop', .42, run), ('turn-loop', .7, turn), ('jump', .9, jump), ('attack', .95, attack), ('cast', 1.5, cast), ('hit', .6, hit), ('guard-loop', 1.6, guard), ('victory-loop', .9, victory), ('faint', 1.5, faint)):
    R.anim(n, d, f)
a.export()
shots(a, (0, .08, .28), 1.25, [(None, 0, 40), ('idle-loop', .1, 0), ('idle-loop', 0, 100), ('walk-loop', .3, 60), ('run-loop', .2, 80), ('attack', .30, 60), ('attack', .44, 60), ('cast', .6, 40), ('guard-loop', 0, 40), ('victory-loop', .25, 25), ('faint', 1, 40), ('idle2', .3, 60)])
