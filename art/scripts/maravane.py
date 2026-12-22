"""Maravane, the tide kite: rare. A sea serpent that swims through air, sail fins and a banner crest."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

clear()
UP = [(0, .24, 1.22), (0, .22, 1.50), (0, .06, 1.78), (0, -.18, 1.96), (0, -.42, 2.02)]
DN = [(0, .24, 1.22), (0, .12, .94), (0, -.04, .70), (0, .02, .46), (0, .30, .36), (0, .66, .44), (0, 1.0, .64), (0, 1.26, .92)]
EYE, LOOK, ER = (.118, -.60, 2.075), (.80, -.60, .06), .046
bones = {'root': ((0, 0, 0), (0, .2, 0), None), 'hips': ((0, .24, 1.22), (0, .30, 1.30), 'root')}
NB, TB = ['spine', 'chest', 'neck', 'neck2'], [f'tail{i}' for i in range(1, 8)]
for L, P in ((NB, UP), (TB, DN)):
    for i, n in enumerate(L):
        bones[n] = (P[i], P[i + 1], L[i - 1] if i else 'hips')
bones |= {'head': (UP[4], (0, -.80, 1.98), 'neck2'), 'jaw': ((0, -.50, 1.93), (0, -.80, 1.80), 'head')}
W0, W1, W2 = (.17, .06, 1.72), (.58, .12, 1.98), (1.10, .30, 2.10)
for sd, m in (('.L', 1), ('.R', -1)):
    M = lambda v: (m * v[0], v[1], v[2]); bones |= {'wing1' + sd: (M(W0), M(W1), 'chest'), 'wing2' + sd: (M(W1), M(W2), 'wing1' + sd), 'frill' + sd: ((m * .13, -.42, 2.04), (m * .42, -.25, 2.16), 'head'), 'fluke' + sd: (DN[-1], (m * .4, 1.5, 1.05), 'tail7'), 'fin' + sd: ((m * .10, -.02, .68), (m * .36, .10, .52), 'tail3')}
bones |= lid_bones(EYE, ER)
BLUE, SAND, DEEP = '#1f7fb8', '#e6cf9c', '#123a6b'
s = Sculpt(.0084, .06)
s.ball((0, .24, 1.22), .19, 'hips', BLUE); s.tube(UP, [.19, .20, .185, .155, .13], NB, BLUE); s.tube(DN, [.19, .185, .165, .14, .118, .092, .066, .038], TB, BLUE)
s.ball((0, -.50, 2.06), (.155, .19, .13), 'head', BLUE); s.limb((0, -.56, 2.05), (0, -.80, 1.985), .125, .078, 'head', BLUE, k=.06); s.mirror('limb', (.085, -.52, 2.145), (.075, -.74, 2.06), .036, .022, bone='head', color=DEEP, k=.03)
s.limb((0, -.50, 1.915), (0, -.77, 1.815), .100, .056, 'jaw', SAND, k=.03); s.limb((0, -.56, 1.975), (0, -.84, 1.885), .052, .034, 'jaw', op='carve', k=.02); s.limb((0, -.55, 1.93), (0, -.74, 1.87), .038, .026, 'jaw', '#d2506a', k=.01)
s.mirror('ball', EYE, ER * 1.08, bone='head', op='carve', k=.015); s.mirror('ball', (.035, -.868, 2.01), .012, bone='head', op='carve', k=.012); s.mirror('ball', (.18, .07, 1.72), (.08, .13, .11), bone='wing1.L', color=BLUE, k=.08); s.build()
a = Asset('maravane', s, bones, tris=14000, soft=.045, csoft=.03)
AX = spline(DN[::-1][:-1] + UP, 90); AT = unit(np.gradient(AX, axis=0)); AL = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(AX, axis=0), axis=1))])


def body(P):
    """Length along the body, and how much a point faces the belly (front of the curve)."""
    D = np.stack([((P - q) ** 2).sum(1) for q in AX], 1); i = D.argmin(1); r = unit(P - AX[i]); b = np.cross(np.array([1, 0, 0], np.float32), AT[i]); b = b * np.where((b * A(0, -1, -.2)).sum(1, keepdims=True) < 0, 1, 1); return AL[i] + ((P - AX[i]) * AT[i]).sum(1), (r * b).sum(1)


sg = 1 if body(np.array([[0, .0, 1.22]], np.float32))[1][0] > 0 else -1


def paint(P, N, C):
    l, b = body(P); b = b * sg; head = sstep(-.42, -.50, P[:, 1]) * (P[:, 2] > 1.7); bel = sstep(.35, .55, b) * (1 - head); band = ((l * 15) % 1); C = mix(C, lin(SAND), bel); C = C * (1 - .42 * bel * sstep(.80, .97, band))[:, None]
    f1, f2, c = worley(P * 26); sc = (1 - bel) * (1 - .5 * head); C = C * (1 - .14 * sc * (1 - sstep(0, .22, f2 - f1)))[:, None] * (1 + .10 * sc * (c - .5))[:, None]; C = mix(C, lin(DEEP), sstep(-.35, -.85, b) * (1 - head) * .85)
    st = np.exp(-((b - .22) / .07) ** 2) * (1 - head) * (l > .5); C = mix(C, lin('#5ff0ff'), st * .75); C = mix(C, lin(SAND), sstep(.0, -.5, N[:, 2]) * head * .8 * (P[:, 2] > 1.93))
    mth = (np.abs(P[:, 0]) < .085) * (P[:, 1] < -.50) * np.exp(-((P[:, 2] - (1.955 + (P[:, 1] + .56) * .32)) / .045) ** 2) * (np.abs(N[:, 2]) > .4); C = mix(C, lin('#7a1a38'), np.clip(mth * 1.3, 0, .9)); return C, .34 + .2 * bel, st * .5


a.sculpt(lambda P, N: (lambda l, b: .006 * sstep(.35, .55, b * sg) * np.sin(l * 15 * TAU / 2 % PI))(*body(P)) + .0008 * sstep(.03, .2, (lambda w: w[1] - w[0])(worley(P * 26))), paint); pt = a.parts
eyes(a, EYE, LOOK, ER, iris='#fff27a', iris2='#38d6a0', pupil_r=.52, slit=.3, iris_r=.88, lid_col='#123a6b', emit=.4, lidded=.35)
F1, F2, FE = '#17609c', '#54c4ee', '#c8fbff'
for sd, m in (('.L', 1), ('.R', -1)):
    M = lambda *v: (m * v[0], v[1], v[2]); wb = ['wing1' + sd, 'wing2' + sd]
    pt.fan([[M(.16, -.04, 1.80), M(.55, -.02, 2.16), M(1.02, .16, 2.38), M(1.42, .44, 2.36)], [M(.17, .02, 1.74), M(.60, .10, 1.96), M(1.02, .30, 2.02), M(1.36, .56, 1.90)], [M(.18, .08, 1.68), M(.54, .20, 1.76), M(.88, .38, 1.70), M(1.12, .60, 1.50)], [M(.17, .14, 1.60), M(.44, .26, 1.54), M(.66, .40, 1.38), M(.80, .56, 1.16)], [M(.15, .20, 1.50), M(.30, .30, 1.36), M(.40, .40, 1.20), M(.44, .48, 1.02)]], [wb] * 5, F1, F2, FE, .5, .20, 14, 8, .024, DEEP)
    pt.fan([[(m * .12, -.46, 2.12), M(.26, -.34, 2.34), M(.40, -.14, 2.50)], [M(.13, -.42, 2.06), M(.34, -.28, 2.18), M(.54, -.08, 2.22)], [M(.13, -.40, 2.00), M(.32, -.26, 2.00), M(.48, -.08, 1.94)], [M(.12, -.40, 1.94), M(.24, -.28, 1.86), M(.34, -.14, 1.74)]], [['frill' + sd]] * 4, '#e0a02c', '#ffd76a', '#fff4c0', .3, .22, 9, 6, .013, DEEP)
    pt.fan([[(0, 1.22, .88), M(.22, 1.42, 1.12), M(.52, 1.50, 1.38)], [(0, 1.24, .90), M(.22, 1.56, 1.04), M(.50, 1.84, 1.14)], [(0, 1.26, .92), M(.08, 1.56, 1.00), M(.16, 1.78, 1.02)]], [['fluke' + sd]] * 3, F1, F2, FE, .5, .25, 10, 7, .018, DEEP)
    pt.fan([[M(.09, -.04, .78), M(.30, .00, .66), M(.52, .10, .50)], [M(.10, -.02, .70), M(.26, .10, .54), M(.42, .24, .36)], [M(.09, .02, .62), M(.18, .14, .48), M(.26, .26, .34)]], [['fin' + sd]] * 3, F1, F2, FE, .4, .2, 8, 6, .012, DEEP)
    pt.horn([M(.09, -.76, 1.955), M(.22, -.92, 1.86), M(.30, -.86, 1.66), M(.38, -.70, 1.56)], [.014, .012, .009, .003], 'head', '#e0a02c', '#ffe48a', n=18, sides=7, tip_emit=.6)
    for i in range(6):
        f = i / 5; pt.horn([M(.088 - .040 * f, -.62 - .235 * f, 1.985 - .045 * f), M(.086 - .038 * f, -.625 - .235 * f, 1.925 - .045 * f - (.03 if i == 4 else 0))], [.012, .001], 'head', '#f2ead2', '#ffffff', n=4, sides=6, rough=.2)
        pt.horn([M(.072 - .034 * f, -.60 - .20 * f, 1.930 - .075 * f), M(.072 - .034 * f, -.61 - .20 * f, 1.975 - .075 * f)], [.011, .001], 'jaw', '#f2ead2', '#ffffff', n=4, sides=6, rough=.2)
SP = AX[::-1]; ST = -AT[::-1]  # dorsal sail from brow to tail
for i in range(4, 82, 3):
    f = i / 89; back = np.cross(ST[i], A(1, 0, 0)); back = back * (1 if np.dot(back, A(0, 1, .3)) > 0 or i > 60 else -1) ; back = back if i < 60 or np.dot(back, pb_) > 0 else -back; pb_ = back; p, n = s.ray(SP[i], back, .4); h = keys(f, (0, .16), (.12, .30), (.35, .24), (.7, .13), (1, .05)); pt.plate(p - n * .02, unit(back * .75 + ST[i] * .75), -ST[i] + back * .8, h * 1.25, h * .72, a.at(p), '#123a6b', '#2f8fd0' if i % 2 else '#e0a02c', edge='#ffd76a' if i % 2 == 0 else FE, edge_emit=.3, thick=.10, curl=.05, point=.9, wmax=.35, rough=.35)
for i, (x, h) in enumerate(((0, .36), (.05, .30), (-.05, .30), (.10, .22), (-.10, .22))):
    pt.plate((x, -.55 + abs(x) * .8, 2.155 - abs(x) * .2), (x * 2.4, .72, .72), (0, -.7, .7), h, .115, 'head', '#123a6b', '#e0a02c', edge='#fff0b0', edge_emit=.3, thick=.2, curl=.15, point=.95, rough=.4)
a.build(); R = Rig(a.arm, exaggerate={'head': 1.32}); X = a.eye_axes; JW = -9


def swim(p, t, n=1, tail=7, neck=3, flap=9, z=.05, wsweep=0, c=0):
    """Travelling wave through the whole body with wing sculling; c coils the tail inward."""
    w = t * TAU * n; p.mv('hips', 0, 0, z * S_(w)); p.wave(TB, tail, w, .75, 'x', 1.5, off=c); p.wave(TB, tail * .6, w * 1 + 1, .8, 'z', 1.5); p.wave(NB, neck, w - 1, .7, 'x'); p.rot('head', x=-neck * 1.2 * S_(w - 2.6)); f = S_(w + .4); g = S_(w - .7); p.lr('wing1', y=-flap * f, z=-wsweep).lr('wing2', y=-flap * 1.2 * g, z=-wsweep * .7); p.lr('frill', z=-5 * S_(w - 1), y=-4 * g).lr('fluke', y=-8 * S_(w - 4)).lr('fin', y=-14 * g)


def idle(p, t):
    swim(p, t, 1); p.rot('neck', z=6 * S_(t * TAU + 1)).rot('head', z=6 * S_(t * TAU)).rot('jaw', x=JW + 2 * S_(t * TAU)); lids(p, X, max(blink(t, .4), blink(t, .8)), .05, 4)


def idle2(p, t):  # barrel roll with fins fanned
    swim(p, t, 2, flap=14); k = ease((t - .15) / .6); p.rot('hips', z=360 * k); q = S_(PI * min(max((t - .1) / .75, 0), 1)); p.mv('hips', 0, 0, .28 * q); p.lr('wing1', y=-24 * q).lr('frill', z=-26 * q).rot('jaw', x=JW + 16 * q); lids(p, X, .3 * q, .5 * q, -4)


def walk(p, t): swim(p, t, 1, 9, 4, 14, .05, 8); p.rot('hips', x=12).rot('neck', x=-6).rot('head', x=-6).rot('jaw', x=JW); lids(p, X, 0, .05, 4)
def run(p, t): swim(p, t, 1, 11, 6, 20, .08, 26, -5); p.rot('hips', x=34).rot('neck', x=-12).rot('neck2', x=-10).rot('head', x=-12).rot('jaw', x=JW + 4); p.lr('frill', z=24); lids(p, X, .1, .15, 12)
def turn(p, t): swim(p, t, 1, 7, 3, 10); p.rot('hips', y=-8).rot('spine', z=8).rot('neck', z=12).rot('head', z=10).rot('jaw', x=JW); lids(p, X)


def jump(p, t):
    h = keys(t, (.2, 0), (.5, 1), (.85, 0)); c = keys(t, (0, 0), (.2, 1), (.34, 0)); swim(p, t, 1, 6); p.mv('hips', 0, 0, .9 * h - .2 * c).rot('hips', x=-16 * h + 10 * c); p.lr('wing1', y=30 * c + -20 * h); p.wave(TB, 9 * h, PI / 2, 0, 'x'); p.rot('jaw', x=JW); lids(p, X)


def attack(p, t):  # coils, then whips forward with a bite
    w = keys(t, (0, 0), (.34, 1), (.44, 0)); g = keys(t, (.34, 0), (.46, 1), (.60, .9), (1, 0)); swim(p, t, 1, 5, 2, 6, .02); p.mv('root', 0, .26 * w - .95 * g, 0).mv('hips', 0, 0, .12 * w - .22 * g).rot('hips', x=-14 * w + 30 * g).rot('spine', x=-12 * w + 8 * g).rot('neck', x=-20 * w + 12 * g).rot('neck2', x=14 * w - 4 * g).rot('head', x=26 * w - 22 * g).rot('jaw', x=JW + 44 * keys(t, (.2, 0), (.42, 1), (.50, 0))); p.wave(TB, 13 * w - 9 * g, PI / 2, 0, 'x'); p.lr('wing1', y=-34 * w + 24 * g, z=-30 * g).lr('frill', z=-26 * w); lids(p, X, .1, .2, 22)


def cast(p, t):  # wings gather the tide overhead and sweep it down
    c = keys(t, (0, 0), (.44, 1), (.54, 0)); b = keys(t, (.46, 0), (.56, 1), (.82, .9), (1, 0)); swim(p, t, 2, 5, 2, 5, .03); p.mv('hips', 0, .08 * c - .10 * b, .32 * c - .04 * b).rot('hips', x=-14 * c + 14 * b).rot('neck', x=-18 * c + 8 * b).rot('head', x=-14 * c + 6 * b).rot('jaw', x=JW + 12 * c + 34 * b); p.lr('wing1', y=-46 * c + 26 * b, z=22 * b).lr('wing2', y=-34 * c + 24 * b).lr('frill', z=-28 * (c + b)); p.wave(TB, 10 * c, PI / 2, 0, 'x'); lids(p, X, .5 * c, .2, 14)


def hit(p, t):
    k = keys(t, (0, 0), (.14, 1), (.45, .35), (1, 0)); swim(p, t, 1, 5); p.mv('hips', 0, .20 * k, -.06 * k).rot('spine', x=-12 * k).rot('neck', x=-20 * k, z=12 * k).rot('head', x=-14 * k, z=16 * k, y=16 * k).rot('jaw', x=JW + 26 * k); p.wave(TB, -11 * k, PI / 2, 0, 'x'); p.lr('wing1', y=28 * k, z=-20 * k); lids(p, X, .9 * k, .7 * k, -8)


def guard(p, t):  # wraps itself in its sails
    swim(p, t, 1, 3, 1, 2, .03); p.rot('spine', x=12).rot('neck', x=18).rot('neck2', x=14).rot('head', x=14).rot('jaw', x=JW); p.lr('wing1', z=62, y=14).lr('wing2', z=58, y=8).lr('frill', z=30); p.wave(TB, -9, PI / 2, 0, 'x'); lids(p, X, .3, .3, 16)


def victory(p, t): swim(p, t, 1, 11, 5, 26, .12); p.rot('hips', y=8 * S_(t * TAU)).rot('neck', x=-12).rot('head', x=-12, y=8 * S_(t * TAU)).rot('jaw', x=JW + 22); p.lr('frill', z=-20); lids(p, X, .3, .8, -6)


def faint(p, t):
    k = keys(t, (.08, 0), (.62, 1)); b = keys(t, (.62, 0), (.70, 1), (.82, 0)); p.mv('hips', 0, .2 * k, -1.05 * k + .05 * b).rot('hips', x=-6 * k, y=0).rot('spine', x=34 * k).rot('chest', x=34 * k).rot('neck', x=24 * k).rot('neck2', x=2 * k).rot('head', x=-14 * k, y=16 * k).rot('jaw', x=JW + 12 * k); p.rot('tail1', x=-62 * k).rot('tail2', x=-6 * k).rot('tail3', x=26 * k, z=14 * k).rot('tail4', x=34 * k, z=18 * k).rot('tail5', x=22 * k, z=16 * k).rot('tail6', x=18 * k, z=10 * k); p.lr('wing1', y=34 * k, z=-10 * k).lr('wing2', y=22 * k).lr('frill', y=30 * k); lids(p, X, k, .6 * k, 0)


for n, d, f in (('idle-loop', 3.2, idle), ('idle2', 3, idle2), ('walk-loop', 1.5, walk), ('run-loop', .9, run), ('turn-loop', 1.6, turn), ('jump', 1.1, jump), ('attack', 1.15, attack), ('cast', 1.8, cast), ('hit', .65, hit), ('guard-loop', 2.2, guard), ('victory-loop', 1.2, victory), ('faint', 1.8, faint)):
    R.anim(n, d, f)
a.export()
shots(a, (0, .25, 1.35), 3.5, [('idle-loop', .1, 35), ('idle-loop', 0, 0), ('idle-loop', 0, 90), ('run-loop', .3, 70), ('attack', .46, 60), ('cast', .44, 30), ('guard-loop', 0, 30), ('faint', 1, 60)])
