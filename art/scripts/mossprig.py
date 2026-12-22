"""Mossprig, the walking moss cushion: common, sleepy, two stone feet and a garden on its back."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

clear()
LEG = [(.085, .01, .13), (.105, -.025, .085), (.10, .0, .045), (.10, -.07, .02)]
EYE, LOOK, ER = (.078, -.158, .235), (.34, -.93, .08), .040
bones = {'root': ((0, 0, 0), (0, .1, 0), None), 'hips': ((0, .02, .12), (0, .02, .22), 'root'), 'chest': ((0, .02, .20), (0, .02, .30), 'hips'), 'head': ((0, 0, .22), (0, -.12, .24), 'chest'),
         'stem1': ((0, .01, .37), (0, .02, .45), 'chest'), 'stem2': ((0, .02, .45), (0, -.01, .54), 'stem1'), 'leaf.L': ((0, -.01, .54), (.14, -.02, .60), 'stem2'), 'leaf.R': ((0, -.01, .54), (-.14, -.02, .60), 'stem2'),
         'arm.L': ((.17, -.05, .19), (.25, -.10, .15), 'chest'), 'arm.R': ((-.17, -.05, .19), (-.25, -.10, .15), 'chest')}
bones |= {k: v for k, v in quad_legs(LEG, LEG).items() if k[0] == 'h'} | lid_bones(EYE, ER)
MOSS, FACE, STONE = '#5e8a35', '#d9b27c', '#7d7f86'
s = Sculpt(.0026, .04)
s.ball((0, .02, .215), (.195, .185, .165), 'chest', MOSS); s.ball((0, .02, .14), (.17, .165, .09), 'hips', MOSS)
s.ball((0, -.075, .205), (.145, .125, .115), 'head', FACE, k=.02); s.mirror('ball', (.085, -.155, .165), (.04, .03, .028), bone='head', color='#e79a72', k=.04)
s.ball((0, -.205, .205), (.020, .016, .014), 'head', '#8a5a3c', k=.02); s.mirror('ball', EYE, ER * 1.08, bone='head', op='carve', k=.01)
s.mirror('limb', (.16, -.05, .19), (.235, -.095, .15), .036, .030, bone='arm.L', color='#8a6a45', k=.03)
s.mirror('limb', LEG[0], LEG[1], .055, .05, bone='hU.L', color=STONE, k=.03); s.mirror('limb', LEG[1], LEG[2], .05, .048, bone='hL.L', color=STONE, k=.02); s.mirror('ball', (.10, -.025, .042), (.062, .078, .042), bone='hF.L', color=STONE, k=.015)
s.tube([(0, .01, .34), (.008, .025, .42), (0, .02, .47), (0, -.01, .54)], [.026, .018, .014, .011], ['stem1', 'stem2'], '#8fb84a')
s.build(); a = Asset('mossprig', s, bones, tris=9000, soft=.02, csoft=.008)


def paint(P, N, C):
    stone = sstep(.115, .085, P[:, 2]) * (np.abs(P[:, 0]) > .03); C = C * (1 - .35 * stone * (fbm(P * 40) > .06))[:, None]
    m = np.exp(-((P[:, 2] - (.178 + 1.2 * P[:, 0] ** 2 * 3)) / .0045) ** 2) * (np.abs(P[:, 0]) < .055) * (P[:, 1] < -.14); C = mix(C, lin('#4a2418'), m * .9)
    fr = sstep(.02, .035, np.abs(fbm(P * 22, 2, 3))) * 0; bark = np.abs(np.sin(P[:, 0] * 90 + 5 * noise(P * 18))) ** 6 * (P[:, 1] < -.05) * (P[:, 2] > .28); C = C * (1 - .3 * bark)[:, None]
    return C, np.full(len(P), .85), fr


a.sculpt(lambda P, N: .006 * fbm(P * 16) + .0035 * fbm(P * 60) * (P[:, 1] > -.04), paint); pt = a.parts
eyes(a, EYE, LOOK, ER, iris='#6fc24a', iris2='#23622f', iris_r=.86, pupil_r=.52, lid_col='#a9804f', lidded=.25)
rng = np.random.RandomState(3); g = PI * (3 - 5 ** .5)
for i in range(190):  # fibonacci coat of moss tufts, parted around the face
    z = 1 - 1.55 * (i + .5) / 190; r = math.sqrt(1 - z * z); d = A(C_(i * g) * r, S_(i * g) * r, z)
    if d[1] < -.12 and d[2] < .80 and abs(d[0]) < .80 and d[1] < -.2 - .1 * abs(d[0]):
        continue
    p, n = s.ray((0, .02, .21), d, .4); dn = unit(A(0, 0, -1) + A(*(d * A(1, 1, 0))) * .25 + rng.normal(size=3) * .22); w = .058 + .02 * rng.rand(); k = rng.rand()
    pt.plate(p - dn * .02 - n * .004, dn + n * .38, n, w * 1.5, w, 'chest' if p[2] > .15 else 'hips', '#2f5524' if k < .6 else '#3c6428', '#8fb83e' if k < .75 else '#b9cf52', thick=.3, curl=.12, point=.75, wmax=.4, rough=.85, nu=6, nv=5)
for m, sd in ((1, 'L'), (-1, 'R')):
    pt.plate((0, -.01, .535), (m * .85, -.25, .45), (-m * .4, -.2, .9), .20, .105, 'leaf.' + sd, '#4f8a2c', '#a6d648', edge='#d6ee7a', thick=.10, curl=-.30, point=.9, wmax=.45, nu=10, nv=7, rough=.45)
    for q in (-1, 0, 1):
        pt.rock((m * (.10 + q * .033), -.092 + abs(q) * .01, .022), (.020, .022, .020), 'hF.' + sd, '#8b8d94', seed=q + 4, facets=10, sub=3)
for c, h, r in (((.09, .09), .07, .055), ((.03, .15), .05, .038), ((-.10, .10), .055, .045)):  # mushrooms
    p, n = s.ray((0, .02, .2), (c[0], c[1], .16), .4); pt.horn([p - n * .01, p + n * h * .6, p + n * h], [.014, .010, .011], 'chest', '#efe2c4', '#f7eed6', n=7, sides=9)
    u = np.linspace(0, 1, 9); an = np.linspace(0, TAU, 20, endpoint=False); q = unit(np.cross(n, A(1, 0, 0))); w = np.cross(n, q); V, C = [], []
    for i, x in enumerate(u):
        for y in an:
            V.append(p + n * (h + r * .75 * C_(x * PI / 2 * 1.12)) + (q * C_(y) + w * S_(y)) * r * S_(x * PI / 2 * 1.12)); C.append(lin('#c4452e') * (1 - .4 * x) if noise(A(x * 4, C_(y) * 2, S_(y) * 2)[None], 5)[0] < .28 else lin('#fbeed0'))
    pt.add(V + [p + n * h * .95], [[i * 20 + j, i * 20 + (j + 1) % 20, (i + 1) * 20 + (j + 1) % 20, (i + 1) * 20 + j] for i in range(8) for j in range(20)] + [[180, 160 + j, 160 + (j + 1) % 20] for j in range(20)], np.array(C + [lin('#e8d2a8')]), 'chest', 0, .4)
a.build(); R = Rig(a.arm); X = a.eye_axes; L, Q = leg('h', 'L'), leg('h', 'R')


def sq(p, k):
    """Volume-preserving squash: positive flattens."""
    p.scl('chest', 1 + .5 * k, 1 - k, 1 + .5 * k)


def stem(p, x=0, z=0, l=0):
    p.rot('stem1', x=x * .5, y=z * .5).rot('stem2', x=x, y=z).lr('leaf', y=l)


def idle(p, t):
    b = S_(t * TAU * 2); p.ik(L).ik(Q); sq(p, .03 * b); stem(p, 5 * S_(t * TAU * 2 - .8), 7 * S_(t * TAU), 7 * b); p.rot('chest', z=5 * S_(t * TAU)); p.lr('arm', y=5 * b); lids(p, X, max(.18 + .1 * S_(t * TAU), blink(t, .42), blink(t, .85)), .15, -4)


def idle2(p, t):  # nods off, tips over, jolts awake
    k = keys(t, (0, 0), (.5, 1), (.56, 0)); j = keys(t, (.54, 0), (.6, 1), (.75, 0)); p.ik(L).ik(Q); sq(p, .09 * k - .14 * j); p.mv('hips', 0, 0, .03 * j).rot('chest', x=20 * k + 2 * S_(t * 40) * j, y=8 * k); stem(p, 24 * k - 20 * j, 14 * k, 22 * k - 26 * j); p.lr('arm', y=20 * k - 40 * j); lids(p, X, max(k ** .5, .0) * .98 + keys(t, (.8, 0), (.86, 1), (.92, .1)) * (t > .8), .3 * k, -10 * j)


def hop(p, t, h, dist, wob):
    a_ = keys(t, (.18, 0), (.52, 1), (.84, 0)); c = keys(t, (0, .7), (.16, 1), (.3, -.7), (.6, -.1), (.84, 0), (.93, 1), (1, .7)); y = keys(t, (.18, .5), (.84, -.5)); y = (.5 - (t + .18) / .36 * .5) * 0 + y * 1.0
    if t < .18:
        y = -.5 + 0; y = keys(t, (0, 0), (.18, .5))
    if t > .84:
        y = keys(t, (.84, -.5), (1, 0))
    for ch, m in ((L, 1), (Q, -1)):
        p.ik(ch, 0, y * dist, h * a_ * .9, 26 * a_)
    p.mv('hips', 0, 0, h * a_ - .025 * max(c, 0)); sq(p, .13 * c); p.rot('chest', x=8 * keys(t, (0, 1), (.35, -1), (.84, .4), (1, 1)), z=wob * S_(t * TAU)); stem(p, -24 * keys(t, (0, 0), (.3, 1), (.7, -1), (1, 0)), 0, -20 * a_ + 12 * max(c, 0)); p.lr('arm', y=-34 * a_); lids(p, X, .12, .15)


def attack(p, t):
    w = keys(t, (0, 0), (.3, 1), (.42, 0)); g = keys(t, (.3, 0), (.45, 1), (.6, .9), (1, 0)); u = keys(t, (.3, 0), (.38, 1), (.5, 0)); p.mv('root', 0, .06 * w - .30 * g, .10 * u); p.ik(L).ik(Q); sq(p, .2 * w - .16 * g * (1 - g * .5)); p.rot('chest', x=-18 * w + 34 * g); stem(p, -30 * w + 34 * g); p.lr('arm', y=-30 * w + 20 * g); lids(p, X, .25, .3, 20)


def cast(p, t):
    c = keys(t, (0, 0), (.42, 1), (.52, 0)); b = keys(t, (.42, 0), (.55, 1), (.82, 1), (1, 0)); p.ik(L).ik(Q); sq(p, .14 * c - .10 * b + .015 * S_(t * 90) * b); p.rot('chest', z=14 * S_(t * 40) * b); stem(p, 20 * c - 8 * b, 24 * S_(t * 40 - 1) * b, 34 * c - 34 * b); p.lr('arm', y=20 * c - 55 * b); lids(p, X, .9 * c + .2 * b, .4 * c, -6)


def hit(p, t):
    k = keys(t, (0, 0), (.14, 1), (.45, .3), (1, 0)); p.ik(L).ik(Q); p.mv('hips', 0, .05 * k, 0).rot('chest', x=-22 * k, z=10 * S_(t * 50) * k); sq(p, .12 * k); stem(p, -34 * k, 10 * k, 30 * k); p.lr('arm', y=-44 * k); lids(p, X, k, .8 * k, -14)


def guard(p, t):
    b = S_(t * TAU); p.ik(L).ik(Q); p.mv('hips', 0, 0, -.05); sq(p, .20 + .015 * b); p.rot('chest', x=16); stem(p, 40, 0, 40 + 2 * b); p.lr('arm', y=34); lids(p, X, .75, .5, 8)


def victory(p, t):
    h = abs(S_(t * TAU)); s1 = S_(t * TAU); p.ik(L, 0, 0, .10 * h, 20 * h).ik(Q, 0, 0, .10 * h, 20 * h); p.mv('hips', 0, 0, .12 * h - .012); sq(p, .10 * (1 - h) - .05 * h); p.rot('chest', y=12 * s1, x=-8); stem(p, 0, -20 * s1, -24 * h); p.lr('arm', y=-60 * h); lids(p, X, .3, .95, -8)


def faint(p, t):
    k = keys(t, (.08, 0), (.55, 1)); b = keys(t, (.55, 0), (.65, 1), (.78, 0)); p.mv('hips', 0, .05 * k, .05 * k + .03 * b).rot('hips', x=-84 * k + 6 * b); p.rot('hU.L', x=20 * k, y=-14 * k).rot('hU.R', x=30 * k, y=14 * k); sq(p, .05 * k); stem(p, -30 * k, 12 * k, 40 * k); p.lr('arm', y=30 * k); lids(p, X, k, .6 * k, -8)


def jump(p, t): hop(p, t, .22, 0, 0)
def turn(p, t): hop(p, t, .05, .0, 0)


for n, d, f in (('idle-loop', 4, idle), ('idle2', 4, idle2), ('walk-loop', .72, lambda p, t: hop(p, t, .07, .17, 0)), ('run-loop', .5, lambda p, t: hop(p, t, .13, .34, 0)), ('turn-loop', .6, turn), ('jump', .8, jump), ('attack', .9, attack), ('cast', 1.5, cast), ('hit', .6, hit), ('guard-loop', 1.8, guard), ('victory-loop', .9, victory), ('faint', 1.4, faint)):
    R.anim(n, d, f)
a.export()
shots(a, (0, 0, .27), .75, [('idle-loop', .1, 30), ('idle-loop', 0, 0), ('idle-loop', 0, 150), ('run-loop', .5, 60), ('attack', .45, 60), ('cast', .7, 20), ('victory-loop', .25, 20), ('faint', 1, 40)])
