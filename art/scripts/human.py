"""People of Mythwild. One body, one rig, different clothes: blender -P human.py (name from MW_WHO)."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *

WHO = {
    'explorer': dict(skin='#e2a67c', hair='#5b2f22', hair2='#a65a34', coat='#2f6b63', trim='#e0b04a', shirt='#efe2c6', pants='#4b3a34', boots='#6e4429', scarf='#d1503a', iris='#5cc0a0', iris2='#1c5a56', style='swept', tall=1.0, cloak=None, seed=1),
    'maren': dict(skin='#a86d4c', hair='#c9c6cf', hair2='#f2eff2', coat='#6a3d62', trim='#e8c46a', shirt='#e6d8c0', pants='#39324a', boots='#4a3040', scarf='#e0a63c', iris='#c79a3e', iris2='#5c3410', style='bun', tall=1.03, cloak='#4a2c50', seed=2),
    'tobin': dict(skin='#f0bd96', hair='#d9862c', hair2='#ffc45e', coat='#b5622f', trim='#f3e3b4', shirt='#7ea04a', pants='#55613a', boots='#4b3524', scarf='#5d8a3a', iris='#6f9ae0', iris2='#23407c', style='crop', tall=.90, cloak=None, seed=3)}
name = os.environ.get('MW_WHO', 'explorer'); W = WHO[name]
clear()
ARM = [(.150, .010, 1.262), (.262, .030, 1.055), (.340, -.035, .860), (.368, -.060, .770)]
LEG = [(.082, .000, .840), (.098, -.022, .475), (.102, .022, .100), (.108, -.090, .030)]
EYE, LOOK, ER = (.053, -.082, 1.508), (.12, -.99, -.02), .041
SC = [(-.04, .085, 1.33), (-.09, .16, 1.24), (-.12, .20, 1.10), (-.13, .21, .95)]
bones = {'root': ((0, 0, 0), (0, .1, 0), None), 'hips': ((0, .01, .88), (0, .01, .98), 'root'), 'spine': ((0, .01, .98), (0, .01, 1.12), 'hips'), 'chest': ((0, .01, 1.12), (0, .01, 1.30), 'spine'),
         'neck': ((0, .01, 1.32), (0, -.005, 1.40), 'chest'), 'head': ((0, -.005, 1.40), (0, -.005, 1.62), 'neck'), 'jaw': ((0, -.04, 1.43), (0, -.11, 1.405), 'head')}
for i in range(3):
    bones[f'scarf{i + 1}'] = (SC[i], SC[i + 1], f'scarf{i}' if i else 'chest')
for i in range(3):
    bones[f'cape{i + 1}'] = ((0, .13 + .03 * i, 1.28 - .27 * i), (0, .16 + .03 * i, 1.01 - .27 * i), f'cape{i}' if i else 'chest')
bones |= quad_legs(ARM, LEG) | lid_bones(EYE, ER)
SKIN, COAT, SHIRT, PANTS, BOOT, TRIM = (W[k] for k in ('skin', 'coat', 'shirt', 'pants', 'boots', 'trim'))
s = Sculpt(.0040, .035)
s.ball((0, .01, .905), (.135, .105, .10), 'hips', PANTS); s.ball((0, .012, 1.02), (.112, .088, .12), 'spine', COAT); s.ball((0, .005, 1.18), (.142, .100, .135), 'chest', COAT, k=.06)
s.limb((0, .012, .985), (0, .012, .875), .118, .150, 'hips', COAT, k=.012)  # coat skirt
s.limb((0, .012, 1.29), (0, -.005, 1.41), .050, .046, 'neck', SKIN, k=.02)
s.tube([(-.128, .012, .985), (0, -.100, .978), (.128, .012, .985), (0, .122, .985), (-.128, .012, .985)], [.017] * 5, 'hips', '#5a3a26', k=.004)
s.ball((0, .008, 1.530), (.122, .128, .128), 'head', SKIN); s.ball((0, -.030, 1.455), (.088, .092, .066), 'head', SKIN, k=.05); s.ball((0, -.082, 1.415), (.036, .032, .024), 'head', SKIN, k=.035)
s.mirror('ball', (.062, -.080, 1.468), (.036, .030, .030), bone='head', color=SKIN, k=.03); s.ball((0, -.132, 1.478), (.0125, .017, .012), 'head', SKIN, k=.016); s.limb((0, -.122, 1.515), (0, -.132, 1.482), .007, .009, 'head', SKIN, k=.012)
s.mirror('ball', (.053, -.128, 1.508), (.029, .040, .030), bone='head', op='carve', k=.006); s.mirror('ball', (.124, .008, 1.495), (.013, .026, .034), bone='head', color=SKIN, rot=(0, 0, 18), k=.008)
s.ball((0, -.121, 1.440), (.019, .010, .0055), 'head', '#b8584c' if name != 'maren' else '#8a4038', k=.008)
s.mirror('limb', ARM[0], ARM[1], .058, .046, bone='fU.L', color=COAT, k=.04); s.mirror('ball', (.155, .010, 1.262), (.066, .062, .058), bone='fU.L', color=COAT, k=.04)
s.mirror('limb', ARM[1], (.318, -.016, .915), .045, .044, bone='fL.L', color=COAT, k=.025); s.mirror('limb', (.312, -.012, .930), (.338, -.032, .868), .052, .044, bone='fL.L', color=BOOT, k=.005)
s.mirror('ball', (.352, -.045, .818), (.028, .040, .045), bone='fF.L', color=BOOT, rot=(0, -14, 0), k=.012)
for i in range(4):
    y = -.075 + i * .021; s.mirror('limb', (.360, y, .800), (.366 - abs(i - 1.5) * .002, y * 1.02, .735 + (.012 if i in (0, 3) else 0)), .0118, .0095, bone='fF.L', color=SKIN if i < 9 else BOOT, k=.006)
s.mirror('limb', (.340, -.070, .825), (.330, -.108, .785), .0135, .011, bone='fF.L', color=SKIN, k=.01)
s.mirror('limb', LEG[0], LEG[1], .082, .058, bone='hU.L', color=PANTS, k=.03); s.mirror('limb', LEG[1], (.101, .012, .30), .056, .054, bone='hL.L', color=PANTS, k=.02)
s.mirror('limb', (.100, .006, .335), LEG[2], .068, .050, bone='hL.L', color=BOOT, k=.006); s.mirror('limb', (.100, .004, .345), (.100, .006, .318), .064, .066, bone='hL.L', color='#a9794c', k=.004)
s.mirror('ball', (.105, -.030, .050), (.058, .118, .060), bone='hF.L', color=BOOT, k=.025); s.mirror('box', (.105, -.028, .012), (.042, .100, .014), bone='hF.L', color='#2c1e18', r=.010, k=.004); s.build()
a = Asset(name, s, bones, tris=12000, soft=.020, csoft=.003); a.sub = 'characters'


def paint(P, N, C):
    x, y, z = P.T; face = (y < -.05) * (z > 1.40) * (z < 1.62); C = mix(C, lin('#e2705a'), np.exp(-(((np.abs(x) - .066) / .026) ** 2 + ((z - 1.468) / .018) ** 2)) * face * .42); C = mix(C, lin('#e2705a'), np.exp(-(x / .014) ** 2 - ((z - 1.478) / .014) ** 2) * face * .3)
    C = mix(C, lin('#7a2c26'), np.exp(-((z - 1.4405 - .9 * x * x * 4) / .0022) ** 2) * (np.abs(x) < .030) * face * .85)
    shirt = (np.abs(x) < .052 * sstep(.96, 1.28, z) + .006) * (y < -.05) * (z < 1.30) * (z > .99); C = mix(C, lin(SHIRT), shirt * 1.0)
    seam = np.exp(-((np.abs(x) - .052 * sstep(.96, 1.28, z) - .010) / .0045) ** 2) * (y < -.05) * (z > .99) * (z < 1.29); hem = np.exp(-((z - .858) / .010) ** 2) * (np.abs(x) < .2) + np.exp(-((np.abs(x) - .305) / .3) ** 2) * 0; C = mix(C, lin(TRIM), np.clip(seam + hem * (np.hypot(x, y) > .12), 0, 1) * .95)
    skin = np.linalg.norm(C - lin(SKIN), axis=1) < .12; weave = noise(P * A(170, 170, 60)); C = C * np.where(skin, 1, .93 + .10 * weave)[:, None]
    return C, np.where(skin, .55, .85), np.zeros(len(P))


def folds(P, N):
    z = P[:, 2]; cloth = (z < 1.30) * (z > .34); el = np.exp(-((z - 1.055) / .05) ** 2) * (np.abs(P[:, 0]) > .2) + np.exp(-((z - .475) / .05) ** 2) + np.exp(-((z - 1.0) / .05) ** 2) * (np.abs(P[:, 0]) < .2) * .5; return cloth * (.0035 * fbm(P * 13) + .0032 * el * np.sin(z * 210 + 9 * noise(P * 9)))


a.sculpt(folds, paint); pt = a.parts
eyes(a, EYE, LOOK, ER, iris=W['iris'], iris2=W['iris2'], iris_r=.56, pupil_r=.30, slit=.85, lid_col=SKIN, lidded=.10); rng = np.random.RandomState(W['seed']); H0, H1 = W['hair'], W['hair2']; HC = A(0, .008, 1.53)
for m in (1, -1):  # brows and lashes
    pt.horn([(m * .024, -.133, 1.553), (m * .050, -.131, 1.563), (m * .084, -.108, 1.553)], [.0035, .0062, .0015], 'head', H0, H0, n=8, sides=6)
    pt.horn([(m * .024, -.122, 1.526), (m * .050, -.127, 1.539), (m * .076, -.116, 1.530), (m * .088, -.102, 1.521)], [.0008, .0034, .0040, .0008], 'lidU.' + 'LR'[m < 0], '#2a1712', '#2a1712', n=10, sides=5)


def lock(d, flow, L, w, curl=.05, off=.0, hue=None):
    d = unit(A(d)); p, n = s.ray(HC, d, .3); f = unit(A(flow) - n * float(np.dot(A(flow), n)) * .85); pt.plate(p - f * L * .18 + n * (.004 + off), f + n * .10, n, L, w, 'head', H0, H1 if hue is None else hue, thick=.32, curl=curl, point=.95, wmax=.35, rough=.42, nu=8, nv=6, ridge=.5)


for i in range(150):  # scalp coverage
    z = 1 - 1.5 * (i + .5) / 150; g = i * 2.39996; r = math.sqrt(1 - z * z); d = A(C_(g) * r, S_(g) * r, z)
    front = -d[1]
    if front > .15 and d[2] < .60 + .1 * abs(d[0]) or (abs(d[0]) > .55 and d[1] < -.10 and d[2] < .10) or (d[2] < -.30 and W['style'] != 'swept'):
        continue
    if W['style'] == 'swept':
        lock(d, (.35 * d[0] + .25, .55 + .2 * d[1], -.75 + .3 * d[2]), .115 + .03 * rng.rand(), .055, .20 * rng.rand(), .004)
    elif W['style'] == 'bun':
        lock(d, unit(A(0, .55, .62) - d), .10, .050, -.08)
    else:
        lock(d, (d[0] * .8 + rng.normal() * .3, d[1] * .5 + .2, .25 * rng.normal() - .15), .070, .044, .32)
if W['style'] == 'swept':  # fringe swept to one side, plus a tail
    for i in range(9):
        x = -.62 + i * .155; lock((x, -.74, .74), (.9 - .2 * x, -.35, -.62), .115 - .03 * abs(x), .050, .16, .008)
    for i in range(12):
        g = i * 2.4; o = A(C_(g), 0, S_(g)) * .018; pt.plate(A(0, .125, 1.565) + o, A(o[0] * 9, .55, -.62 - .04 * i), A(o[0] * 20, .5, .55), .21 - .006 * i, .055, 'head', H0, H1, thick=.3, curl=.12, point=.95, rough=.42)
if W['style'] == 'bun':
    for i in range(11):
        x = -.72 + i * .144; lock((x, -.72, .66), (.55 * np.sign(x + .01), .35, .30), .11, .046, .02, .004)
    for i in range(22):
        g = i * 2.4; z = 1 - 2 * (i + .5) / 22; r = math.sqrt(1 - z * z); d = A(C_(g) * r, S_(g) * r, z); c = A(0, .105, 1.625); pt.plate(c + d * .042, np.cross(d, A(.3, .2, 1)) + d * .1, d, .075, .046, 'head', H0, H1, thick=.35, curl=-.2, point=.6, rough=.4)
    pt.horn([(-.10, .10, 1.60), (0, .11, 1.63), (.12, .115, 1.67)], [.004, .005, .009], 'head', TRIM, '#fff0b0', sides=8)
if W['style'] == 'crop':
    for i in range(9):
        x = -.6 + i * .15; lock((x, -.70, .78), (x * .8, -.6, .35), .085, .046, .35, .003)
# scarf
ring = [(C_(g) * .078, .008 + S_(g) * .072, 1.318 + .014 * S_(g)) for g in np.linspace(0, TAU, 13)]; sc2 = '#%02x%02x%02x' % tuple(min(255, int(int(W['scarf'][i:i + 2], 16) * 1.25)) for i in (1, 3, 5))
for z, r in ((0, .034), (.030, .028)):
    pt.horn([(x * (1 - z * 3), y * (1 - z * 3), h + z) for x, y, h in ring], [r] * 13, 'chest', W['scarf'], sc2, sides=10, n=40, rings=14, ringdepth=.14, rough=.9)
V, C, B = [], [], []; S0 = spline(SC, 16)
for q, (dx, wd) in enumerate(((0, .050), (.055, .042))):
    b0 = len(V)
    for i in range(16):
        f = i / 15
        for j in range(5):
            u = j / 2 - 1; V.append(S0[i] + A(dx * f + u * wd * (.7 + .5 * f), .010 * S_(u * 3 + i * .7) + q * .012, -.02 * abs(u) * (i == 15))); C.append(mix(lin(W['scarf']), lin(TRIM), 1.0 if i in (13, 14) else .18 * f)); x = f * 2.99; k = int(x); B.append({f'scarf{k + 1}': 1.})
    pt.add(V[b0:], [[i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5] for i in range(15) for j in range(4)], np.array(C[b0:]), B[b0:], 0, .9)
if W['cloak']:
    ribs, bl = [], []
    for i in range(7):
        g = math.radians(-78 + 26 * i); f = lambda r, z: (S_(g) * r, .02 + C_(g) * r * .82, z); ribs.append([f(.125, 1.300), f(.200, 1.16), f(.235, .88), f(.285 + .02 * (i % 2), .50)]); bl.append(['chest', 'cape1', 'cape2', 'cape3'])
    pt.fan(ribs, bl, W['cloak'], '#7d4d7e', TRIM, 0, .02, 16, 6, .006)
# flared tunic skirt, open at the front
ribs, bl = [], []
for i in range(15):
    g = math.radians(-168 + 24 * i); f = lambda r, z: (S_(g) * r, .012 + C_(g) * r * .82, z); w = .012 * (-1) ** i; ribs.append([f(.128, .985), f(.158 + w * .4, .89), f(.196 + w, .79), f(.222 + w * 1.6, .705)]); sd = 'L' if S_(g) > 0 else 'R'; bl.append(['hips', 'hips', 'hips', 'hU.' + sd] if abs(S_(g)) > .3 or C_(g) < 0 else ['hips'] * 4)
pt.fan(ribs, bl, COAT, COAT, TRIM, 0, .0, 14, 4, .004)
# belt kit: buckle, satchel, pouches, charms
box = lambda c, h, col, bone, seed=0, rot=None: pt.rock(c, h, bone, col, seed, 0, 3, rot=rot, sharp=16, hi=.5, rough=.7)
box((0, -.118, .980), (.026, .012, .022), TRIM, 'hips'); st = [(-.120, -.055, 1.275), (-.02, -.118, 1.14), (.10, -.085, 1.0), (.150, 0, .95)]; pt.horn(st, [.011] * 4, ['chest', 'chest', 'spine', 'hips'], '#5a3a26', '#6b472e', sides=6, n=18, squash=.5); pt.horn([(-.120, .06, 1.27), (.02, .118, 1.12), (.12, .09, 1.0), (.150, .02, .95)], [.011] * 4, ['chest', 'chest', 'spine', 'hips'], '#5a3a26', '#6b472e', sides=6, n=18, squash=.5)
box((.178, .02, .875), (.048, .082, .075), '#7a4f30', 'hips'); box((.200, .02, .905), (.038, .086, .040), '#8f6038', 'hips'); box((.236, .02, .885), (.008, .014, .016), TRIM, 'hips'); box((-.140, -.045, .945), (.028, .036, .036), '#7a4f30', 'hips')
for i in range(3):
    c = A(-.150 + .012 * i, .035 + .045 * i, .930); pt.crystal(c - A(0, 0, .02), (0, 0, 1), .055, .015, 'hips', '#e8843a', '#ffe9a0', emit=.5, seed=i)
box((.165, .005, 1.292), (.060, .062, .026), '#7a4f30', 'fU.L', rot=(0, 34, 0)); a.build()
R = Rig(a.arm, exaggerate={'head': 1.36, 'fF.L': 1.28, 'fF.R': 1.28, 'hF.L': 1.16, 'hF.R': 1.16}); X = a.eye_axes; L, Q = leg('h', 'L'), leg('h', 'R'); CP = ['cape1', 'cape2', 'cape3']; SCF = ['scarf1', 'scarf2', 'scarf3']


def cloth(p, t, back=0, amp=4, n=1):
    p.wave(SCF, amp * 1.5, t * TAU * n, .8, 'x', 1.4, off=back * 1.2).wave(SCF, amp, t * TAU * n + 1, .9, 'y'); p.wave(CP, amp * .6, t * TAU * n, .8, 'x', 1.4, off=back * .55)


def arms(p, l, r, el=-14, out=-17, er=None):
    """Swing of each arm in degrees (negative is forward), with elbow bend."""
    p.rot('fU.L', x=l, y=-out).rot('fU.R', x=r, y=out).rot('fL.L', x=el).rot('fL.R', x=el if er is None else er)


def idle(p, t):
    s1 = S_(t * TAU); p.ik(L, .015).ik(Q, -.015, .03); p.mv('hips', .008 * s1, 0, .004 * S_(2 * t * TAU) - .012).rot('hips', z=-4).rot('chest', x=1.2 * S_(2 * t * TAU), z=4).rot('head', z=5 * S_(t * TAU + .7), x=1.5 * s1); arms(p, 3 + 1.5 * s1, 3 - 1.5 * s1); cloth(p, t, 0, 3, 2); lids(p, X, max(.02, blink(t, .2, .02), blink(t, .62, .02), blink(t, .67, .02)))


def idle2(p, t):  # shades eyes, scans the horizon
    k = keys(t, (0, 0), (.18, 1), (.8, 1), (1, 0)); p.ik(L, .02).ik(Q, -.02, .05); p.mv('hips', 0, 0, -.012).rot('chest', z=16 * S_((t - .2) * 7) * k).rot('head', z=22 * S_((t - .2) * 7 + .3) * k, x=-4 * k); arms(p, 3, 3); p.rot('fU.R', x=-88 * k, y=-26 * k, z=-10 * k).rot('fL.R', x=-86 * k, y=20 * k, z=34 * k); cloth(p, t, 0, 4, 2); lids(p, X, .25 * k, .2 * k)


def walk(p, t):
    gait(p, t, [(L, 0), (Q, .5)], .62, .09, .6, toe=26); s1 = S_(t * TAU + PI / 2); p.mv('hips', .012 * S_(t * TAU), 0, .014 * S_(2 * t * TAU + .6) - .030).rot('hips', z=-7 * s1, y=2.5 * S_(t * TAU)).rot('chest', z=11 * s1, x=3).rot('head', z=-4 * s1, x=-2); arms(p, 24 * -s1 * -1, 24 * -s1, -20); cloth(p, t, 7, 5); lids(p, X)


def run(p, t):
    gait(p, t, [(L, 0), (Q, .5)], 1.18, .24, .40, toe=46); s1 = S_(t * TAU + PI / 2); p.mv('hips', 0, 0, .035 * S_(2 * t * TAU + .9) - .035).rot('hips', z=-11 * s1, x=5).rot('chest', z=19 * s1, x=11).rot('neck', x=-5).rot('head', z=-8 * s1, x=-6); arms(p, 48 * s1 - 6, -48 * s1 - 6, -78, -12); cloth(p, t, 38, 9, 2); lids(p, X, .08, .08, 6)


def sneak(p, t):
    gait(p, t, [(L, 0), (Q, .5)], .46, .08, .62, toe=20); s1 = S_(t * TAU + PI / 2); p.mv('hips', 0, .03, -.20 + .008 * S_(2 * t * TAU)).rot('hips', x=18, z=-6 * s1).rot('spine', x=14).rot('chest', x=12, z=10 * s1).rot('neck', x=-14).rot('head', x=-22, z=-4 * s1); arms(p, -34 + 12 * s1, -34 - 12 * s1, -58, -22); cloth(p, t, 14, 4); lids(p, X, .15, .15, 8)


def sneakidle(p, t):
    s1 = S_(t * TAU); p.ik(L, .02, -.12).ik(Q, -.02, .12, .015, 18); p.mv('hips', 0, .02, -.24 + .005 * s1).rot('hips', x=16).rot('spine', x=14).rot('chest', x=12 + s1).rot('neck', x=-14).rot('head', x=-20, z=8 * s1); arms(p, -36, -30, -62, -22); cloth(p, t, 6, 3); lids(p, X, max(.15, blink(t, .5, .03)), .15, 8)


def jump(p, t):
    c = keys(t, (0, .4), (.18, 1), (.4, 0)); h = keys(t, (.15, 0), (.5, 1)); p.mv('hips', 0, 0, -.12 * c); p.ik(L, 0, -.10 * h, .20 * h, 10 * h).ik(Q, 0, .16 * h, .10 * h, 40 * h) if True else 0; p.rot('chest', x=14 * c - 4 * h).rot('head', x=-6 * h); arms(p, 40 * c - 70 * h, 40 * c - 30 * h, -40, -16 - 26 * h); cloth(p, t, -24 * h, 4); lids(p, X, 0, .05)


def fall(p, t):
    s1 = S_(t * TAU); p.ik(L, .02, -.08, .16 + .02 * s1, 12).ik(Q, -.02, .14, .10 - .02 * s1, 34); p.rot('chest', x=8).rot('head', x=10); arms(p, -34 + 8 * s1, -34 - 8 * s1, -36, -58); cloth(p, t, 74, 10, 2); lids(p, X, 0, 0, -8)


def throw(p, t):  # steps in and lobs a charm
    w = keys(t, (0, 0), (.32, 1), (.46, 0)); g = keys(t, (.34, 0), (.50, 1), (.68, .8), (1, 0)); p.mv('hips', 0, .04 * w - .10 * g, -.03 * w - .05 * g).rot('hips', z=-20 * w + 16 * g).rot('chest', z=-28 * w + 30 * g, x=-8 * w + 14 * g).rot('head', z=36 * w - 34 * g); p.ik(L, .02, -.22 * g - .06 * w, .06 * w, 0).ik(Q, -.02, .10 + .02 * g - .10 * (1 - max(w, g)), 0, 24 * g); arms(p, -50 * w + 20 * g, 0, -30, -18); p.rot('fU.R', x=60 * w - 104 * g, y=50 * w).rot('fL.R', x=-84 * w + 4 * g); cloth(p, t, 14 * g, 6); lids(p, X, .1, .1, 10)


def talk(p, t):
    s1 = S_(t * TAU); q = S_(t * TAU * 2); idle(p, t); p.rot('fU.L', x=-24 - 8 * q, y=-6).rot('fL.L', x=-62 - 14 * S_(t * TAU * 2 + 1), z=-16 * s1).rot('fF.L', y=20 * q).rot('head', x=3 * q, y=4 * s1); p.rot('chest', z=5 * s1)


def cheer(p, t):
    h = abs(S_(t * TAU)); p.ik(L, .02, 0, .12 * max(h - .2, 0), 20 * h).ik(Q, -.02, 0, .12 * max(h - .2, 0), 20 * h); p.mv('hips', 0, 0, .14 * h - .05).rot('chest', x=-8).rot('head', x=-10, y=6 * S_(t * TAU)); arms(p, -156 - 12 * h, -156 + 12 * h, -26, -20); cloth(p, t, 20 * (1 - h), 8, 2); lids(p, X, .35, .9, -6)


for n, d, f in (('idle-loop', 4.6, idle), ('idle2', 4.5, idle2), ('walk-loop', 1.0, walk), ('run-loop', .62, run), ('sneak-loop', 1.2, sneak), ('sneakidle-loop', 3, sneakidle), ('jump', .5, jump), ('fall-loop', .7, fall), ('throw', .9, throw), ('talk-loop', 3, talk), ('cheer-loop', .9, cheer)):
    R.anim(n, d, f)
a.export()
shots(a, (0, 0, .88), 1.55, [('idle-loop', 0, 25), ('idle-loop', 0, 160), ('run-loop', .1, 70), ('throw', .32, 40)] if name == 'explorer' else [('idle-loop', 0, 25), ('talk-loop', .2, 0)])
