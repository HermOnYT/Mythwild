"""World layout: heightfield, paint maps and object placement for the Willowmere valley. x east, z south, metres, water level 0."""
import os, sys, json; sys.path.insert(0, os.path.dirname(__file__))
from mw import *
OUT = os.path.join(GAME, 'terrain'); os.makedirs(OUT, exist_ok=True); N = 513; H = 256.0
g = np.linspace(-H, H, N, dtype=np.float32); X, Z = np.meshgrid(g, g)  # [row=z, col=x]
nz = lambda s, o=4, sd=0: fbm(np.stack([X.ravel() / s, Z.ravel() / s, np.full(X.size, sd * 7.3 + .5)], -1), o, sd).reshape(N, N)
blob = lambda x, z, r, soft=.5: 1 - sstep(r * (1 - soft), r, np.hypot(X - x, Z - z) + 9 * W)
W = nz(38, 3, 1)


def dist(path, n=160):
    P = spline(path, n); d = np.full((N, N), 1e9, np.float32); t = np.zeros((N, N), np.float32)
    for i in range(n - 1):
        a, b = P[i], P[i + 1]; ab = b - a; u = np.clip(((X - a[0]) * ab[0] + (Z - a[1]) * ab[1]) / (ab @ ab), 0, 1); q = np.hypot(X - a[0] - u * ab[0], Z - a[1] - u * ab[1]); t = np.where(q < d, (i + u) / (n - 1), t); d = np.minimum(d, q)
    return d, t


RIVER = [(-22, -186), (-8, -150), (24, -112), (4, -66), (-30, -28), (-14, 16), (34, 40), (62, 84), (82, 128), (128, 160), (172, 186)]
TX = spline(RIVER, 160); I0 = np.hypot(TX[:, 0] - 20, TX[:, 1] - 40).argmin(); BC = TX[I0]; TN = unit(TX[I0 + 1] - TX[I0 - 1]); BN = np.array([TN[1], -TN[0]])  # bridge centre, river tangent, crossing direction
PATHS = [[(-8, 98), (-26, 70), (-52, 46), (-88, 34), (-132, 30), (-160, 14)], [(-8, 98), (10, 70), tuple(BC - BN * 15), tuple(BC), tuple(BC + BN * 15), (56, -2), (80, -18), (108, -44), (130, -78)], [(-52, 46), (-62, 4), (-66, -46), (-80, -96), (-92, -136), (-94, -156)], [(-8, 98), (-24, 128), (-62, 152), (-104, 164)], [(-8, 98), (22, 112), (44, 142), (84, 176), (104, 196)]]
dr, tr = dist(RIVER); fen = blob(-160, 30, 88); crag = blob(156, -84, 118, .35); forest = blob(-96, -120, 112); mead = blob(-72, 156, 92); lake = 1 - sstep(44, 78, np.hypot((X - 186) * .9, Z - 196) + 14 * W); vil = 1 - sstep(24, 46, np.hypot(X + 8, Z - 100))
h = 6.5 + 5.5 * nz(75) + 2.2 * nz(24, 3, 2)
h = h * (1 - forest * .8) + (9 + 7 * nz(60, 4, 3)) * forest * .8; h = h * (1 - fen * .92) + fen * (.75 + 1.5 * nz(17, 3, 4)); h = h * (1 - mead * .6) + mead * .6 * (8 + 3 * nz(50, 2, 5))
c = 30 * crag * (.65 + .8 * nz(48, 3, 6)) + 2; st = 6.5; q = c / st; c = (np.floor(q) + sstep(.62, .95, q - np.floor(q))) * st; h = h * (1 - crag) + (h * .4 + c) * crag  # terraces
wall = np.maximum(np.abs(X), np.abs(Z)) + 13 * nz(45, 3, 8); h = h + 46 * sstep(196, 246, wall) * (1 - .8 * lake) * (.75 + .9 * nz(30, 4, 9))
h = h + 25 * sstep(-178, -197, Z + 5 * W) * sstep(110, 40, np.abs(X + 22))  # waterfall cliff
rw = 9 + 5 * nz(30, 2, 11) + 9 * np.exp(-((tr - .03) / .04) ** 2) + 26 * sstep(.86, 1, tr)
bank = sstep(rw + 15, rw * .55, dr) * (1 - .0 * lake); h = h * (1 - bank) + np.minimum(h, -2.3 + .6 * nz(9, 2, 12)) * bank; h = h * (1 - lake) + (-4.2 + nz(20, 2, 13)) * lake
isl = 1 - sstep(4, 11, np.hypot(X - 190, Z - 200)); h = h * (1 - isl) + 1.7 * isl
h = h * (1 - vil) + 7.0 * vil; h = np.where(crag + (wall > 190) > .2, h, h)
ruin = 1 - sstep(13, 26, np.hypot(X + 95, Z + 170)); h = h * (1 - ruin) + 12.5 * ruin; top = 1 - sstep(12, 22, np.hypot(X - 150, Z + 98)); h = h * (1 - top) + 22 * top
path = np.zeros((N, N), np.float32); avg = lambda a, k: a if k == 0 else avg((np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1) + 4 * a) / 8, k - 1)
sm = avg(h, 90)
for p in PATHS:  # paths ease the ground beneath them so every trail is walkable
    d, _ = dist(p); k = sstep(9, 2.5, d) * (h > .4); h = h * (1 - k) + np.maximum(sm, .9) * k; path = np.maximum(path, sstep(3.0 + W * 1.2, 1.2, d))
br = (dr < rw) & (path > 0); by = sstep(15, 6, dr)  # bridge site
bu = np.abs((X - BC[0]) * BN[0] + (Z - BC[1]) * BN[1]); bv = np.abs((X - BC[0]) * TN[0] + (Z - BC[1]) * TN[1]); am = (1 - sstep(3.5, 9, bv)) * sstep(6.8, 8.6, bu) * (1 - sstep(16, 26, bu)); h = np.where(am > .01, np.maximum(h, 1.25 * am - 2.4 * (1 - am)), h)
path = np.maximum(path, .85 * (1 - sstep(8, 13, np.hypot(X + 8, Z - 98) + 3 * W))); h = avg(h, 2)
bx, bz = 19.5, 47.0; ab = 1 - sstep(5.5, 9, np.hypot(X - bx, Z - bz)); 
gz, gx = np.gradient(h); slope = np.hypot(gx, gz); at = lambda A_, x, z: A_[int(np.clip(round(z + H), 0, N - 1)), int(np.clip(round(x + H), 0, N - 1))]
sand = sstep(1.5, .5, h) * (1 - fen * .75); rock = sstep(.75, 1.25, slope); path = path * (h > .3)
grass = np.clip((1 - path * 1.15) * (1 - rock * 1.2) * sstep(.5, 1.0, h) * (.55 + .8 * nz(14, 3, 15) + .35), 0, 1) * (1 - .4 * forest) * (1 - .35 * crag); grass = np.where(np.hypot(X + 95, Z + 170) < 11, grass * .3, grass)
h.astype(np.float32).tofile(os.path.join(OUT, 'height.bin'))


def png(name, *ch):
    im = bpy.data.images.new(name, N, N, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; a = np.stack([np.clip(c, 0, 1)[::-1] for c in ch], -1).astype(np.float32); im.pixels.foreach_set(a.ravel()); im.filepath_raw = os.path.join(OUT, name + '.png'); im.file_format = 'PNG'; im.save()


png('splat', path, rock, sand, np.maximum(forest, .0)); png('biome', fen, crag, mead, np.clip(grass, .004, 1))
# ── placement ──
rng = np.random.RandomState(12); put = {}; big = []


def place(name, x, z, yaw=None, s=1.0, sink=0.0, y=None):
    yaw = rng.rand() * 360 if yaw is None else yaw; put.setdefault(name, []).append([x, (at(h, x, z) if y is None else y) - sink, z, math.radians(yaw), s])


def scatter(names, count, density, gap, smin=.8, smax=1.25, sink=.0, hmin=1.0, smax_slope=.75, keep=True, group=1):
    """Dart throwing against a density map, kept clear of paths, water and other large things."""
    D = density * (h > hmin) * (slope < smax_slope) * (path < .25); n = 0
    for _ in range(count * 14):
        if n >= count:
            break
        x, z = rng.uniform(-238, 238, 2)
        if rng.rand() > at(D, x, z):
            continue
        s = rng.uniform(smin, smax)
        if keep:
            if any((x - a) ** 2 + (z - b) ** 2 < (gap * s + r) ** 2 for a, b, r in big):
                continue
            big.append((x, z, gap * s * .5))
        for j in range(group):
            u, v = (x, z) if j == 0 else (x + rng.normal() * 1.3, z + rng.normal() * 1.3)
            if abs(u) < 250 and abs(v) < 250 and at(h, u, v) > hmin * .8 and at(path, u, v) < .4:
                place(names[rng.randint(len(names))], u, v, None, s * rng.uniform(.8, 1.1) if j else s, sink * s); n += 1


V = lambda x, z, r: big.append((x, z, r))
for x, z, yaw, s in ((-30, 98, 90, 1.0), (-20, 122, 150, .95), (12, 118, 215, 1.05), (17, 94, 270, .95), (-24, 78, 40, .9)):  # cottages face the green
    place('cottage', x, z, yaw, s, .12); V(x, z, 5)
place('waystone', -8, 96, 0, 1.0, .02); V(-8, 96, 3); place('campfire', 3, 104, 0, 1.2, .02); V(3, 104, 2.5); place('log', 3, 107.2, 5, .8, .1); place('log', 6.3, 103, 95, .7, .1); place('sign', -14.5, 85, 20, 1.1); place('sign', 11, 84, -30, 1.1); place('crates', 11.5, 99, 20, 1.1); place('crates', -25, 104, 200, 1); place('tent', 8, 126.5, 60, 1.25); V(8, 126.5, 2.5)
for x, z, yw in ((-14, 92, 200), (-1, 90, 300), (-15, 106, 130), (4, 112, 60), (-34, 58, 60), (-82, 30, 80), (30, 34, 200), (-68, -20, 10), (-84, -106, 160), (12, 79, 30), (-46, 142, 200), (32, 128, 330)):
    place('lantern', x, z, yw, 1.15)
for i in range(7):
    a = math.radians(200 + 20 * i); place('fence', -8 + 34 * C_(a) * 1.05, 100 + 34 * S_(a) * 0 + 30 + 0 * i, 0, 1) if False else None
for i in range(6):
    place('fence', -38 + 2.75 * 0, 108 + 2.6 * i, 90, 1.05); place('fence', -5 + 2.7 * i, 131.5, 0, 1.05)
c_ = BC; tn = TN; byaw = math.degrees(math.atan2(BN[0], BN[1])); tx = TX
R0 = (-95, -170)  # ruins
place('guardian', R0[0], R0[1] - 9, 0, 1.35, .25); V(R0[0], R0[1] - 9, 4); place('arch', R0[0], R0[1] + 13, 0, 1.15, .1); V(R0[0], R0[1] + 13, 3)
for i in range(8):
    a = PI * 2 * (i + .5) / 8; x, z = R0[0] + 11 * C_(a), R0[1] + 11 * S_(a) * .95; place('pillar' if i % 3 else 'pillar_broken', x, z, i * 45, 1.0, .1); V(x, z, 1.5)
V(*R0, 9); V(150, -98, 12); V(-8, 98, 15)
for x, z, r in ((150, -98, 0),):
    for i in range(7):
        a = TAU * i / 7 + .3; place('crystal_a' if i % 2 else 'crystal_b', x + 13 * C_(a), z + 13 * S_(a), None, 1.5 + .7 * (i % 3), .15); V(x + 13 * C_(a), z + 13 * S_(a), 2)
fr = np.clip(forest * 1.2, 0, 1); open_ = (1 - fr) * (1 - fen) * (1 - crag) * (1 - vil); near = sstep(rw + 16, rw + 5, dr) * (h > 1)
scatter(['tall_a', 'tall_b', 'tall_a'], 430, fr * (wall < 232), 3.6, .85, 1.35, .15); scatter(['tall_a', 'tall_b'], 90, near * (1 - fen) * (1 - vil) * .8, 5.2, .9, 1.25, .15); scatter(['oak_a', 'oak_b'], 170, open_ * (.18 + .9 * np.clip(nz(42, 2, 21) + .1, 0, 1)) * (1 - mead * .7), 5.5, .85, 1.35, .15)
scatter(['birch'], 120, open_ * (.1 + np.clip(nz(33, 2, 22), 0, 1)) + mead * .12 + crag * .25, 3.0, .85, 1.25, .1, group=1); scatter(['oak_a', 'tall_a', 'tall_b'], 330, sstep(190, 206, wall) * sstep(248, 236, wall) * (1 - lake), 4.6, .9, 1.4, .2, smax_slope=1.6)
scatter(['mushtree_a', 'mushtree_b', 'mushtree_c', 'mushtree_c'], 120, fen, 3.8, .75, 1.45, .1, .35); scatter(['cliff_a', 'cliff_b', 'spire'], 60, crag * (slope > .5) + sstep(188, 200, wall) * .25 * (1 - lake), 6, .7, 1.25, .8, 2, 9); scatter(['spire', 'cliff_a'], 14, crag * .6, 8, .8, 1.3, .6, 4, 9); scatter(['cliff_b', 'rock_c'], 16, fen * .4, 6, .5, .9, .4, .3)
for x, z, s, a in ((-46, -192, 3.0, 'cliff_a'), (3, -192, 2.8, 'cliff_a'), (-66, -184, 2.4, 'cliff_b'), (22, -183, 2.4, 'cliff_b'), (-36, -201, 2.6, 'cliff_b'), (-8, -201, 2.5, 'cliff_b'), (-33, -209, 2.0, 'cliff_a'), (-11, -209, 1.9, 'cliff_a'), (-37, -196, 1.9, 'spire'), (-6, -196, 1.8, 'spire'), (-22, -216, 2.4, 'cliff_b')):
    place(a, x, z, None, s, 2.0)
scatter(['rock_a', 'rock_b', 'rock_c'], 240, .15 + crag * .9 + near * .7, 1.6, .45, 1.5, .25, -.6, 2); scatter(['crystal_a', 'crystal_b'], 34, crag, 2.2, .5, 1.2, .1, 3); scatter(['log'], 26, fr + open_ * .15, 2.6, .8, 1.2, .12, group=1); scatter(['berrybush'], 26, open_ * .5 + mead * .4, 2, .8, 1.2, .05)
scatter(['bush', 'bush_low', 'bush'], 420, .22 + fr * .5 + near * .7, 1.0, .7, 1.5, .08); K_ = dict(gap=0, keep=False)
scatter(['fern'], 1500, fr * .9 + near * .3 + .04, smin=.8, smax=1.8, group=3, **K_); scatter(['bigleaf'], 520, near * .9 + fen * .35 + fr * .12, smin=.8, smax=1.7, group=2, **K_); scatter(['daisy'], 1500, mead * .8 + open_ * .3 + vil * .3, smin=.8, smax=1.4, group=6, **K_); scatter(['poppy'], 700, mead * .5 + near * .4, smin=.7, smax=1.3, group=4, **K_); scatter(['bluebell'], 1200, fr * .3 + mead * .35 + near * .2, smin=.8, smax=1.4, group=7, **K_)
scatter(['plume'], 1500, fen * .9 + crag * .12, smin=.9, smax=1.9, group=6, hmin=.15, **K_); scatter(['shroom'], 330, fr * .4 + fen * .4, smin=.8, smax=1.7, group=2, **K_); scatter(['glowcap'], 420, fen * .8 + fr * .10, smin=.8, smax=2.0, group=3, hmin=.2, **K_)
LP = (h < -.25) * (h > -1.6) * (fen * .8 + near * 0 + .12); n = 0
while n < 240:
    x, z = rng.uniform(-235, 235, 2)
    if rng.rand() < at(LP, x, z) and at(dr, x, z) > 4:
        place('lilypad', x, z, None, rng.uniform(.8, 1.5), y=.02); n += 1
man, buf = {}, []
for k_, v in put.items():
    man[k_] = [sum(len(b) for b in buf), len(v)]; buf.append(v)
np.array([r for b in buf for r in b], np.float32).tofile(os.path.join(OUT, 'props.bin'))
json.dump(dict(props=man, bridge=[float(c_[0]), float(c_[1]), byaw], river=np.round(tx[::4], 2).tolist(), heights=dict(village=float(at(h, -8, 98)), bridge=[float(at(h, c_[0] + s_ * 12 * tn[1], c_[1] - s_ * 12 * tn[0])) for s_ in (-1, 1)])), open(os.path.join(OUT, 'world.json'), 'w'))
print('EXPORT terrain', {k_: len(v) for k_, v in put.items()}, 'h', h.min(), h.max(), 'bridge', c_, byaw, [float(at(h, c_[0] + s_ * 10 * tn[1], c_[1] - s_ * 10 * tn[0])) for s_ in (-1, 1)], 'rw', at(rw, *c_))
# map painting for the in-game map
sl = np.clip(.75 + (gx * .5 - gz * .5) * .55, .45, 1.2)[..., None]; col = np.zeros((N, N, 3), np.float32) + lin('#7fa845'); T3 = lambda a: a[..., None]
for m, c_ in ((forest, '#3f7a3a'), (fen, '#8a8a4e'), (mead, '#a8bf52'), (crag, '#8f8a9c'), (rock, '#77738a'), (sand, '#e2c88c'), (path, '#d9b67c')):
    col = col * (1 - T3(m) * .85) + lin(c_) * T3(m) * .85
wt = T3((h < 0).astype(np.float32)); col = col * sl * (1 - wt) + wt * (lin('#3f8fb0') + (lin('#1f5f8f') - lin('#3f8fb0')) * np.clip(-h / 4, 0, 1)[..., None]); s8 = np.where(col <= .0031, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055); png('map', s8[..., 0], s8[..., 1], s8[..., 2], np.ones((N, N)))

# tileable painter's noise: R soft fbm, G cell cracks, B brush strokes, A fine grain
S = 512; f = np.fft.fftfreq(S) * S; FX, FY = np.meshgrid(f, f); R_ = np.random.RandomState(4)


def band(lo, hi, ax=1.0):
    k = np.hypot(FX * ax, FY / ax); q = np.fft.ifft2(np.fft.fft2(R_.normal(size=(S, S))) * np.exp(-(np.maximum(lo - k, 0) / lo) ** 2 * 4) * np.exp(-np.maximum(k - lo, 0) / hi)).real; q = (q - q.mean()) / q.std(); return np.clip(q * .2 + .5, 0, 1)


pt_ = R_.rand(70, 2) * S; yy, xx = np.mgrid[0:S, 0:S]; dd = np.sort(np.stack([np.hypot((xx - a + S / 2) % S - S / 2, (yy - b + S / 2) % S - S / 2) for a, b in pt_], -1), -1)
N = S; png('noise', band(3, 5), np.clip((dd[..., 1] - dd[..., 0]) / 26, 0, 1), band(7, 9, 2.6), band(40, 40))
