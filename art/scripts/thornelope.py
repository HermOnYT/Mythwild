"""Thornelope, the briar antelope: rose-budded branch horns, moss mane, wooden hooves."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

clear()
FRONT = [(.15, -.34, .95), (.165, -.27, .60), (.155, -.33, .27), (.15, -.38, .02)]
HIND = [(.16, .42, .98), (.195, .27, .66), (.17, .55, .36), (.16, .48, .02)]
TAIL = [(0, .60, 1.12), (0, .74, 1.14), (0, .88, 1.06), (0, 1.0, .92)]
EYE, LOOK, ER = (.086, -.865, 1.578), (.80, -.59, .10), .052
bones = {'root': ((0, 0, 0), (0, .2, 0), None), 'hips': ((0, .30, 1.06), (0, .52, 1.06), 'root'), 'spine': ((0, .28, 1.06), (0, .0, 1.04), 'hips'), 'chest': ((0, .0, 1.04), (0, -.36, 1.08), 'spine'),
         'neck': ((0, -.40, 1.12), (0, -.58, 1.34), 'chest'), 'neck2': ((0, -.58, 1.34), (0, -.74, 1.54), 'neck'), 'head': ((0, -.74, 1.54), (0, -1.08, 1.40), 'neck2'), 'jaw': ((0, -.84, 1.47), (0, -1.05, 1.34), 'head'),
         'ear.L': ((.10, -.74, 1.62), (.28, -.66, 1.60), 'head'), 'ear.R': ((-.10, -.74, 1.62), (-.28, -.66, 1.60), 'head')}
TB = ['tail1', 'tail2', 'tail3']
for i, n in enumerate(TB):
    bones[n] = (TAIL[i], TAIL[i + 1], TB[i - 1] if i else 'hips')
bones |= quad_legs(FRONT, HIND) | lid_bones(EYE, ER)
COAT, CREAM, DARK = '#a8743f', '#f1dfb8', '#4a3a2c'
s = Sculpt(.0072, .10)
s.ball((0, .38, 1.07), (.215, .28, .235), 'hips', COAT); s.ball((0, .10, 1.05), (.20, .30, .225), 'spine', COAT); s.ball((0, -.24, 1.06), (.225, .27, .285), 'chest', COAT); s.ball((0, -.40, .98), (.14, .13, .17), 'chest', CREAM)
s.limb((0, -.34, 1.16), (0, -.58, 1.36), .175, .13, 'neck', COAT); s.limb((0, -.58, 1.36), (0, -.75, 1.55), .13, .105, 'neck2', COAT, k=.06)
s.ball((0, -.80, 1.57), (.112, .13, .11), 'head', COAT, k=.05); s.limb((0, -.86, 1.54), (0, -1.08, 1.425), .092, .060, 'head', CREAM, k=.05); s.ball((0, -1.115, 1.425), (.055, .042, .045), 'head', DARK, k=.03)
s.mirror('ball', (.026, -1.150, 1.435), (.010, .014, .008), bone='head', op='carve', k=.008); s.limb((0, -.86, 1.465), (0, -1.06, 1.365), .055, .036, 'jaw', CREAM, k=.014)
s.mirror('limb', (.06, -.84, 1.64), (.10, -.76, 1.64), .035, .03, bone='head', color=COAT, k=.03); s.mirror('ball', EYE, ER * 1.08, bone='head', op='carve', k=.015)
s.mirror('limb', FRONT[0], FRONT[1], .13, .080, bone='fU.L', color=COAT, k=.09); s.mirror('limb', FRONT[1], FRONT[2], .072, .060, bone='fL.L', color=DARK, k=.03); s.mirror('limb', FRONT[2], (.15, -.35, .10), .062, .066, bone='fF.L', color=DARK, k=.02)
s.mirror('limb', HIND[0], HIND[1], .17, .085, bone='hU.L', color=COAT, k=.09); s.mirror('ball', (.17, .40, .90), (.10, .17, .19), bone='hU.L', color=COAT); s.mirror('limb', HIND[1], HIND[2], .095, .062, bone='hL.L', color=COAT, k=.04); s.mirror('limb', HIND[2], (.16, .51, .10), .064, .066, bone='hF.L', color=DARK, k=.02)
s.tube(TAIL, [.06, .05, .035, .02], TB, COAT); s.build()
a = Asset('thornelope', s, bones, tris=14000, soft=.045, csoft=.03)


def paint(P, N, C):
    y, z = P[:, 1], P[:, 2]; C = mix(C, lin(CREAM), sstep(.1, -.7, N[:, 2]) * sstep(.70, .85, z) * sstep(-.55, -.35, y) * .85); C = mix(C, lin('#5c6b2c'), sstep(.35, .95, N[:, 2]) * sstep(-.6, -.2, y) * .75)
    f1, f2, c = worley(P * 13, 4); C = mix(C, lin('#f6e7bf'), sstep(.26, .20, f1) * sstep(.82, .95, z) * (y > -.15) * (N[:, 2] < .75) * .9)  # fawn dapples
    stripe = sstep(.030, .018, np.abs(np.abs(P[:, 0]) - .052 - .02 * np.sin(y * 20))) * (y < -.84) * (N[:, 2] > .05); C = mix(C, lin('#5a7a2c'), stripe * .9)
    C = mix(C, lin(DARK) * .5, np.exp(-((np.abs(P[:, 0]) - .088) ** 2 + (y + .862) ** 2 + (z - 1.572) ** 2) / .0036) * .9)
    gr = np.abs(noise(P * A(60, 14, 34))); return C * (.97 + .05 * gr)[:, None], np.full(len(P), .75), np.zeros(len(P))


a.sculpt(lambda P, N: .004 * fbm(P * 5), paint); pt = a.parts
eyes(a, EYE, LOOK, ER, iris='#8fd64a', iris2='#1f6b3c', iris_r=.88, pupil_r=.42, slit=1.5, lid_col='#6d4c2c', lidded=.2, emit=.2)
rng = np.random.RandomState(5)
for m, sd in ((1, 'L'), (-1, 'R')):
    M = lambda *v: A(m * v[0], v[1], v[2])
    main = [M(.055, -.78, 1.65), M(.13, -.66, 1.86), M(.24, -.40, 2.08), M(.34, -.08, 2.20), M(.40, .20, 2.42)]; pt.horn(main, [.058, .050, .040, .026, .004], 'head', '#4c3826', '#a98455', n=30, sides=12, rings=13, ringdepth=.16, rough=.7)
    Sx = spline(main, 30)
    for i, d, L in ((9, (.35, -.55, .75), .26), (14, (.55, -.35, .75), .30), (19, (.55, -.25, .95), .27), (24, (.6, -.05, 1.0), .18), (12, (.3, .55, .2), .16)):  # tines with leaves and buds
        d = unit(M(*d)); b = Sx[i]; e = b + d * L; pt.horn([b, b + d * L * .5 + A(0, 0, -.02), e], [.026, .016, .003], 'head', '#4c3826', '#a98455', n=10, sides=8, rings=4)
        for k in range(5):
            q = b + d * L * (.35 + .16 * k); n = unit(rng.normal(size=3) + A(0, 0, .7)); pt.plate(q, unit(d * .5 + unit(rng.normal(size=3))), n, .12, .062, 'head', '#3f7a2a', '#a2cf45', thick=.08, curl=-.2, point=1, nu=5, nv=5, rough=.5)
        for k in range(9):  # rose bud
            x = k * 2.4; q = unit(np.cross(d, A(.2, .9, .1))); w = np.cross(d, q); o = q * C_(x) + w * S_(x); g = .012 + .0025 * k; pt.plate(e + o * g * .6 - d * .02, d * (1.5 - .11 * k) + o * (.25 + .10 * k), o, .062, .055, 'head', '#c22a5c', '#ff9fb6', thick=.12, curl=.25, point=.25, nu=5, nv=5, edge='#ffd0da', edge_emit=.12, rough=.4)
    pt.plate((m * .09, -.755, 1.615), (m * .9, .30, .06), (0, -.55, .85), .25, .105, 'ear.' + sd, '#8a5c32', '#c99a5c', thick=.10, curl=-.05, point=.85, wmax=.45, nu=9)
    pt.plate((m * .10, -.765, 1.612), (m * .9, .28, .05), (0, -.85, .5), .20, .066, 'ear.' + sd, '#e79c86', '#f0c5a5', thick=.05, point=.85, wmax=.45)
for J, t in ((FRONT, 'f'), (HIND, 'h')):  # cloven wooden hooves
    for m, sd in ((1, 'L'), (-1, 'R')):
        y0 = J[3][1]
        for q in (-1, 1):
            x = m * J[3][0] + q * .040; pt.horn([(x, y0 + .02, .125), (x, y0 - .01, .06), (x, y0 - .035, .0)], [.050, .058, .064], t + 'F.' + sd, '#4a3322', '#8a6238', n=9, sides=10, rings=4, rough=.6)
        for k in range(9):
            an = k * TAU / 9; o = A(C_(an), S_(an), 0); pt.plate(A(m * J[3][0], y0 + .015, .17) + o * .056, A(0, 0, -1) + o * .35, o, .15, .075, t + 'F.' + sd, '#4a6a28', '#93b545', thick=.2, point=.8, nu=5, nv=5, rough=.85)
NK = spline([(0, -.80, 1.66), (0, -.68, 1.56), (0, -.52, 1.36), (0, -.34, 1.18), (0, -.12, 1.10), (0, .08, 1.08)], 18); T = unit(np.gradient(NK, axis=0))
for i in range(18):  # mane
    f = i / 17; up = np.cross(T[i], A(1, 0, 0)); up = up if up[2] > 0 else -up; w = keys(f, (0, .06), (.4, .13), (.8, .15), (1, .09)); wd = keys(f, (0, 30), (.35, 85), (.75, 105), (1, 40)); n = 3 + int(5 * S_(f * PI) + .5)
    for j in range(n):
        ph = math.radians(-wd + 2 * wd * (j + .5 * (i % 2) + .25) / n); d = up * C_(ph) + A(1, 0, 0) * S_(ph); p, nn = s.ray(NK[i], d, .5); k = rng.rand(); dn = unit(T[i] * .7 + A(0, .1, -.75 * abs(S_(ph))) + rng.normal(size=3) * .10); pt.plate(p - dn * .03 - nn * .01, dn + nn * .42, nn, w * 1.75, w * .78, a.at(p), '#2f4a1f', '#7da23a' if k < .75 else '#c1cc5e', thick=.28, curl=.14, point=.95, wmax=.35, rough=.85)
for i in range(20):  # chest ruff
    x = (i % 5 - 2) * .065; z = 1.20 - (i // 5) * .085; p, nn = s.ray((x * .5, -.25, z), (x * 2.2, -1, .05), .6); pt.plate(p, A(x, -.1, -1) + nn * .3, nn, .20, .095, a.at(p), '#c9a56a', '#fbeecb', thick=.25, curl=.1, point=.95, wmax=.35, rough=.85)
for i in range(16):  # leaf tail
    f = i / 15; q = spline(TAIL, 16)[i]; an = i * 2.4; o = A(C_(an), 0, S_(an)); d = unit(A(0, .6, -.55) + o * .8); pt.plate(q, d, o + A(0, 0, .3), .24 - .06 * f, .10, TB[min(int(f * 3), 2)], '#3f6a26', '#a6c64a' if i % 3 else '#e2a24a', thick=.12, curl=.1, point=1, rough=.7)
a.build(); R = Rig(a.arm, exaggerate={'head': 1.30, 'tail1': 1.35}); X = a.eye_axes


def plant(p, *skip):
    for c in ALL4:
        if c not in skip:
            p.ik(c)


def idle(p, t):
    s1 = S_(t * TAU); plant(p); p.mv('hips', 0, 0, .007 * s1 - .012).rot('chest', x=.8 * s1).rot('neck', x=2 * s1, z=7 * S_(t * TAU + 1)).rot('neck2', z=7 * S_(t * TAU + .7)).rot('head', x=-2 * s1, z=5 * S_(t * TAU)); p.wave(TB, 10, t * TAU * 2, .6, 'z', 1.4); p.rot('ear.L', z=keys(t, (.2, 0), (.24, 26), (.28, 0), (.32, 20), (.36, 0))).rot('ear.R', z=-keys(t, (.6, 0), (.64, 26), (.7, 0))); lids(p, X, max(blink(t, .3), blink(t, .75)), .05)


def idle2(p, t):  # grazes, then snaps upright listening
    d = keys(t, (0, 0), (.2, 1), (.62, 1), (.72, 0)); q = keys(t, (.68, 0), (.75, 1), (.92, 1), (1, 0)); plant(p); p.mv('hips', 0, -.03 * d, -.05 * d).rot('chest', x=14 * d).rot('neck', x=62 * d - 8 * q, z=4 * S_(t * 14) * d).rot('neck2', x=26 * d).rot('head', x=-22 * d - 4 * q, z=20 * q).rot('jaw', x=5 * abs(S_(t * 60)) * d); p.wave(TB, 14, t * TAU * 3, .6, 'z', 1.4); p.lr('ear', z=20 * q, y=10 * d); lids(p, X, .35 * d, .1)


def walk(p, t):
    gait(p, t, [(leg('h', 'L'), 0), (leg('f', 'L'), .22), (leg('h', 'R'), .5), (leg('f', 'R'), .72)], .62, .13, .62, toe=26); s1 = S_(t * TAU); p.mv('hips', .012 * s1, 0, .012 * S_(2 * t * TAU) - .035).rot('hips', y=2 * s1, z=3 * s1).rot('chest', z=-4 * s1).rot('neck', x=3 * S_(2 * t * TAU + .4)).rot('head', x=-3 * S_(2 * t * TAU + .1), z=2 * s1); p.wave(TB, 9, t * TAU, .6, 'z', 1.4); lids(p, X, .02, .05)


def run(p, t):  # full gallop with airborne phase
    gait(p, t, [(leg('h', 'L'), 0), (leg('h', 'R'), .10), (leg('f', 'L'), .46), (leg('f', 'R'), .58)], 1.25, .30, .36, toe=44); s1 = S_(t * TAU + .4); p.mv('hips', 0, 0, .09 * S_(t * TAU + 1.6) - .02).rot('hips', x=9 * s1).rot('spine', x=-9 * s1).rot('chest', x=-6 * s1).rot('neck', x=20 + 6 * s1).rot('neck2', x=6).rot('head', x=-18 - 3 * s1); p.wave(TB, 9, t * TAU, .5, 'x', 1.3, off=-10); p.lr('ear', z=28); lids(p, X, .1, .15, 10)


def turn(p, t):
    gait(p, t, [(leg('h', 'L'), 0), (leg('f', 'L'), .5), (leg('h', 'R'), .5), (leg('f', 'R'), 0)], .18, .10); p.mv('hips', 0, 0, -.02).rot('chest', z=6).rot('neck', z=14).rot('neck2', z=14).rot('head', z=10); p.wave(TB, 6, t * TAU, .6); lids(p, X, 0, .05)


def jump(p, t):
    h = keys(t, (.22, 0), (.52, 1), (.82, 0)); c = keys(t, (0, 0), (.18, 1), (.3, -.3), (.8, 0), (.88, .8), (1, 0)); p.mv('hips', 0, 0, .95 * h - .14 * c).rot('hips', x=keys(t, (.16, 0), (.34, -20), (.68, 16), (.86, 0)))
    for ch in ALL4:
        p.ik(ch, 0, (.10 if ch[0][0] == 'f' else -.12) * h, 1.05 * h, 40 * h)
    p.rot('neck', x=12 * c - 8 * h).rot('head', x=-8 * h); p.wave(TB, 14 * h, 1, .3, 'x'); lids(p, X, 0, .05)


def attack(p, t):  # paws, lowers the briar, charges, tosses the head
    w = keys(t, (0, 0), (.34, 1), (.44, 0)); g = keys(t, (.34, 0), (.47, 1), (.62, .9), (1, 0)); u = keys(t, (.46, 0), (.56, 1), (.8, 0)); paw = max(S_(t / .32 * PI * 3), 0) * (t < .32); p.mv('root', 0, .16 * w - .80 * g, 0).mv('hips', 0, .02 * w, -.07 * w - .03 * g).rot('chest', x=12 * w + 5 * g - 10 * u).rot('neck', x=46 * w + 34 * g * (1 - u) - 14 * u).rot('neck2', x=24 * w + 20 * g * (1 - u)).rot('head', x=18 * w + 16 * g - 40 * u)
    p.ik(leg('h', 'L'), 0, .16 * g, 0, 14 * g).ik(leg('h', 'R'), 0, .10 * g).ik(leg('f', 'L'), 0, -.14 * g).ik(leg('f', 'R'), 0, .10 * paw - .05 * g, .14 * paw, 30 * paw); p.lr('ear', z=30); p.wave(TB, 14, t * TAU, .5, 'x'); lids(p, X, .2, .2, 22)


def cast(p, t):  # rears up, horns bloom, stamps
    c = keys(t, (0, 0), (.42, 1), (.54, 0)); b = keys(t, (.46, 0), (.56, 1), (.8, .8), (1, 0)); q = S_(t * 90) * b; p.mv('hips', 0, .14 * c, .02 * c - .06 * b).rot('hips', x=-36 * c + 3 * b)
    p.ik(leg('h', 'L'), 0, .02).ik(leg('h', 'R'), 0, -.06)
    for sd, o in (('L', 0), ('R', .1)):
        p.ik(leg('f', sd), 0, -.06 * c, (.62 - o) * c, 46 * c)
    p.rot('neck', x=14 * c + 18 * b).rot('neck2', x=8 * b).rot('head', x=12 * c + 14 * b + q); p.wave(TB, 14, t * TAU * 2, .5, 'z'); p.lr('ear', z=26 * b); lids(p, X, .85 * c, .3 * c + .2 * b, 14 * b)


def hit(p, t):
    k = keys(t, (0, 0), (.14, 1), (.45, .35), (1, 0)); plant(p); p.mv('hips', .02 * S_(t * 60) * k, .10 * k, -.07 * k).rot('chest', x=-5 * k).rot('neck', x=-14 * k, z=14 * k).rot('neck2', x=-10 * k).rot('head', x=-8 * k, z=20 * k, y=14 * k).rot('jaw', x=14 * k); p.lr('ear', z=36 * k); p.wave(TB, 24 * k, 2, .5); lids(p, X, .95 * k, .7 * k, -12)


def guard(p, t):
    b = S_(t * TAU); p.mv('hips', 0, .05, -.13 + .006 * b); p.ik(leg('h', 'L'), .03).ik(leg('h', 'R'), -.03).ik(leg('f', 'L'), .06, -.06).ik(leg('f', 'R'), -.06, -.06); p.rot('chest', x=10).rot('neck', x=48 + b).rot('neck2', x=30).rot('head', x=20); p.lr('ear', z=36); p.wave(TB, 5, t * TAU, .5); lids(p, X, .28, .25, 20)


def victory(p, t):  # prancing trot in place, head high
    s1 = S_(t * TAU)
    for ch, m in ((leg('f', 'L'), 1), (leg('h', 'R'), 1), (leg('f', 'R'), -1), (leg('h', 'L'), -1)):
        k = max(m * s1, 0); p.ik(ch, 0, -.05 * k, .26 * k, 40 * k)
    p.mv('hips', 0, 0, .05 * abs(s1) - .02).rot('hips', y=2 * s1).rot('neck', x=-12, z=6 * s1).rot('head', x=10 + 6 * S_(2 * t * TAU), y=7 * s1); p.wave(TB, 22, t * TAU * 2, .5, 'z', 1.3); p.lr('ear', y=12 * s1); lids(p, X, .35, .8, -6)


def faint(p, t):  # front knees fold, then rolls onto its side
    f = keys(t, (.06, 0), (.36, 1)); k = keys(t, (.3, 0), (.72, 1)); b = keys(t, (.72, 0), (.78, 1), (.88, 0)); p.mv('hips', .25 * k, 0, -.18 * f - .62 * k + .03 * b).rot('hips', y=80 * k, x=14 * f * (1 - k)); far = lambda ch: 1 if ch[0][-1] == 'R' else 0
    for ch in ALL4:
        fr = ch[0][0] == 'f'
        if fr:
            p.rot(ch[0], x=-34 * f + 20 * k).rot(ch[1], x=70 * f - 34 * k).rot(ch[2], x=40 * f * (1 - k) + 14 * k)
        else:
            p.rot(ch[0], x=-14 * f + 20 * k).rot(ch[1], x=30 * f - 6 * k).rot(ch[2], x=-22 * f + 10 * k)
    p.rot('neck', x=26 * f - 6 * k, y=6 * k).rot('neck2', x=14 * f, y=10 * k).rot('head', x=10 * f, y=-14 * k); p.lr('ear', z=20 * k); p.wave(TB, 8 * k, 1, .3); lids(p, X, max(f * .5, k), .6 * k, -8)


for n, d, f in (('idle-loop', 4.4, idle), ('idle2', 5, idle2), ('walk-loop', 1.0, walk), ('run-loop', .52, run), ('turn-loop', .9, turn), ('jump', 1.1, jump), ('attack', 1.25, attack), ('cast', 1.7, cast), ('hit', .6, hit), ('guard-loop', 2, guard), ('victory-loop', .9, victory), ('faint', 1.8, faint)):
    R.anim(n, d, f)
a.export()
shots(a, (0, -.1, 1.2), 2.9, [('idle-loop', .1, 40), ('idle-loop', 0, 5), ('idle-loop', 0, 90), ('walk-loop', .2, 70), ('run-loop', .3, 90), ('attack', .33, 60), ('cast', .42, 60), ('faint', 1, 40)])
