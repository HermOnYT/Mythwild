"""Mythwild asset kit: SDF sculpting, hard-surface parts, texture baking, rigging, IK animation, GLB export.

Conventions: metres, Z up, characters face -Y (becomes +Z in Godot). Left side is +X.
A "body" is a smooth-union SDF baked to textures; "parts" (scales, horns, eyes) are meshes coloured per vertex,
whose UV carries (emission, roughness) because they need no texture.
"""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
GAME = os.path.join(ROOT, 'game', 'assets')
BLEND = os.path.join(ROOT, 'art', 'blend')
PREVIEW = os.path.join(ROOT, 'art', 'preview')
A = lambda *v: np.array(v if len(v) > 1 else v[0], np.float32)


def lin(h):
    """'#rrggbb' to linear RGB."""
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == 1 and np.ndim(a) + np.ndim(b) > 0:
        t = t[:, None]
    return a * (1 - t) + b * t


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    v = np.asarray(v, np.float32)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


# ───────────────────────── noise ─────────────────────────
def _hash(i, seed=0):
    i = i.astype(np.int64)
    h = (i[..., 0] * 374761393 + i[..., 1] * 668265263 + i[..., 2] * 2147483647 + seed * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff).astype(np.float32) / 0xffffff


def noise(P, seed=0):
    i = np.floor(P); f = (P - i).astype(np.float32); u = f * f * (3 - 2 * f)
    r = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1])
        w = np.prod(np.where(o, u, 1 - u), axis=-1)
        r = r + w * _hash(i + o, seed)
    return r * 2 - 1


def fbm(P, oct=4, seed=0):
    r, a = 0, 0.5
    for k in range(oct):
        r = r + a * noise(P, seed + k); P = P * 2.03 + 11.3; a *= 0.5
    return r


def worley(P, seed=0):
    """F1, F2 distances and the id of the nearest cell."""
    i = np.floor(P); f1 = np.full(P.shape[0], 9, np.float32); f2 = f1.copy(); cid = np.zeros_like(f1)
    for c in range(27):
        o = np.array([c % 3 - 1, c // 3 % 3 - 1, c // 9 - 1]); q = i + o
        p = q + np.stack([_hash(q, seed + s) for s in (1, 2, 3)], -1)
        d = np.linalg.norm(P - p, axis=-1)
        near = d < f1
        f2 = np.where(near, f1, np.minimum(f2, d)); f1 = np.where(near, d, f1); cid = np.where(near, _hash(q, seed + 7), cid)
    return f1, f2, cid


# ───────────────────────── splines ─────────────────────────
def spline(pts, n):
    """Catmull-Rom resample of points (any dimension) to n samples."""
    P = np.asarray(pts, np.float32); m = len(P)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for t in np.linspace(0, m - 1, n):
        i = min(int(t), m - 2); f = t - i; a, b, c, d = P[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3))
    return np.array(out, np.float32)


# ───────────────────────── SDF sculpting ─────────────────────────
class Sculpt:
    """Ordered list of smooth SDF operations. Every primitive carries a bone and a colour, which drive skinning and paint."""

    def __init__(self, res, k=0.05):
        self.res, self.k, self.prims = res, k, []

    def _add(self, fn, lo, hi, bone, color, k, op='add', skin=True):
        self.prims.append(dict(fn=fn, lo=A(lo), hi=A(hi), bone=bone, color=None if color is None else lin(color),
                               k=self.k if k is None else k, op=op, skin=skin and op == 'add'))

    def ball(self, c, r, bone, color=None, rot=(0, 0, 0), k=None, op='add'):
        """Ellipsoid. r is a radius or three radii; rot in degrees."""
        c = A(c); r = A([r] * 3 if np.isscalar(r) else r)
        R = np.array(Euler([math.radians(a) for a in rot]).to_matrix(), np.float32)

        def fn(P):
            q = (P - c) @ R
            k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1)
            return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
        m = r.max()
        self._add(fn, c - m, c + m, bone, color, k, op)

    def limb(self, a, b, ra, rb, bone, color=None, k=None, op='add', flat=None):
        """Tapered capsule."""
        a, b = A(a), A(b); ba = b - a; L = float(ba @ ba) + 1e-9

        def fn(P):
            t = np.clip((P - a) @ ba / L, 0, 1)
            return np.linalg.norm(P - a - t[..., None] * ba, axis=-1) - (ra + (rb - ra) * t)
        m = max(ra, rb)
        self._add(fn, np.minimum(a, b) - m, np.maximum(a, b) + m, bone, color, k, op)

    def tube(self, pts, radii, bones, color=None, k=None, n=None):
        """Spline of tapered capsules; bones is one name or a list spread along the length."""
        n = n or max(8, len(pts) * 3)
        S = spline(np.column_stack([np.asarray(pts, np.float32), radii]), n)
        bones = [bones] if isinstance(bones, str) else bones
        for i in range(n - 1):
            b = bones[min(int(i / (n - 1) * len(bones)), len(bones) - 1)]
            self.limb(S[i, :3], S[i + 1, :3], max(S[i, 3], .002), max(S[i + 1, 3], .002), b, color, k if i == 0 else min(self.k, S[i, 3]) * .6)

    def box(self, c, half, bone, color=None, rot=(0, 0, 0), r=0.02, k=None, op='add'):
        c, half = A(c), A(half); R = np.array(Euler([math.radians(a) for a in rot]).to_matrix(), np.float32)

        def fn(P):
            q = np.abs((P - c) @ R) - half + r
            return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
        m = np.linalg.norm(half)
        self._add(fn, c - m, c + m, bone, color, k, op)

    def mirror(self, method, *args, bone, **kw):
        """Call a primitive for both sides. '.L' in bone names becomes '.R'; X of points and Y/Z rotations are flipped."""
        getattr(self, method)(*args, bone=bone, **kw) if method != 'tube' else self.tube(*args, bones=bone, **kw)
        fl = lambda p: [-p[0], p[1], p[2]]
        args = list(args)
        args[0] = [fl(p) for p in args[0]] if method == 'tube' else fl(args[0])
        if method == 'limb':
            args[1] = fl(args[1])
        if 'rot' in kw:
            kw['rot'] = (kw['rot'][0], -kw['rot'][1], -kw['rot'][2])
        sw = lambda b: [x.replace('.L', '.R') for x in b] if isinstance(b, list) else b.replace('.L', '.R')
        getattr(self, method)(*args, bone=sw(bone), **kw) if method != 'tube' else self.tube(*args, bones=sw(bone), **kw)

    def build(self):
        band = self.res * 6
        lo = np.min([p['lo'] for p in self.prims if p['op'] == 'add'], 0) - band
        hi = np.max([p['hi'] for p in self.prims if p['op'] == 'add'], 0) + band
        n = np.ceil((hi - lo) / self.res).astype(int) + 1
        F = np.full(n, 1.0, np.float32); self.lo = lo
        ax = [lo[i] + np.arange(n[i], dtype=np.float32) * self.res for i in range(3)]
        for p in self.prims:
            pad = p['k'] + band
            s = [slice(max(0, int((p['lo'][i] - pad - lo[i]) / self.res)), min(n[i], int((p['hi'][i] + pad - lo[i]) / self.res) + 2)) for i in range(3)]
            G = np.stack(np.meshgrid(*[ax[i][s[i]] for i in range(3)], indexing='ij'), -1)
            d = p['fn'](G).astype(np.float32); f = F[tuple(s)]; k = max(p['k'], 1e-4)
            if p['op'] == 'carve':
                d = -d; h = np.maximum(k - np.abs(f - d), 0) / k; F[tuple(s)] = np.maximum(f, d) + h * h * k * .25
            else:
                h = np.maximum(k - np.abs(f - d), 0) / k; F[tuple(s)] = np.minimum(f, d) - h * h * k * .25
        self.F = np.clip(F, -band, band)
        return self

    def sample(self, P):
        q = np.clip((np.atleast_2d(P) - self.lo) / self.res, 0, np.array(self.F.shape) - 1.001)
        i = q.astype(int); f = q - i; r = 0
        for c in range(8):
            o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); w = np.prod(np.where(o, f, 1 - f), -1)
            j = i + o; r = r + w * self.F[j[:, 0], j[:, 1], j[:, 2]]
        return r

    def normal(self, P):
        P = np.atleast_2d(P); e = self.res * 1.5
        return unit(np.stack([self.sample(P + d) - self.sample(P - d) for d in np.eye(3, dtype=np.float32) * e], -1))

    def ray(self, o, d, far=6.0):
        """Outermost surface point from o along d, with its normal."""
        t = np.arange(0, far, self.res * .5); P = A(o) + t[:, None] * unit(A(d))
        inside = np.where((self.sample(P) < 0) & np.all((P > self.lo) & (P < self.lo + (np.array(self.F.shape) - 1) * self.res), 1))[0]
        p = P[inside[-1]] if len(inside) else A(o)
        return p, self.normal(p)[0]

    def prim_dist(self, P):
        ps = [p for p in self.prims if p['skin']]
        return ps, np.stack([p['fn'](P) for p in ps], -1)

    def weights(self, P, soft):
        """Bone weights from distance to each bone's primitives: robust where heat weighting fails."""
        ps, D = self.prim_dist(P); names = sorted({p['bone'] for p in ps})
        B = np.stack([np.min(D[:, [i for i, p in enumerate(ps) if p['bone'] == b]], 1) for b in names], -1)
        W = np.exp(-(B - B.min(1, keepdims=True)) / soft); W[W < .04] = 0
        k4 = np.sort(W, 1)[:, -4][:, None] if W.shape[1] > 4 else 0
        W = np.where(W >= k4, W, 0); return names, W / W.sum(1, keepdims=True)

    def colors(self, P, soft):
        ps, D = self.prim_dist(P); ix = [i for i, p in enumerate(ps) if p['color'] is not None]
        D = D[:, ix]; W = np.exp(-(D - D.min(1, keepdims=True)) / soft)
        return (W @ np.array([ps[i]['color'] for i in ix]) / W.sum(1, keepdims=True)).astype(np.float32)

    def mesh(self):
        import openvdb as vdb
        g = vdb.FloatGrid(1.0); g.copyFromArray(self.F.astype(np.float32))
        P, Q = g.convertToQuads(isovalue=0.0)
        P = (P * self.res + self.lo).astype(np.float32); Q = Q.astype(np.int64)
        n = np.cross(P[Q[:, 1]] - P[Q[:, 0]], P[Q[:, 2]] - P[Q[:, 0]])
        if (n * self.normal(P[Q[:, 0]])).sum() < 0:
            Q = Q[:, ::-1]
        return P, Q


def neighbours(P, F):
    """Edge-averaged neighbour field operator."""
    e = np.concatenate([F[:, [i, (i + 1) % F.shape[1]]] for i in range(F.shape[1])])
    e = np.concatenate([e, e[:, ::-1]]); cnt = np.maximum(np.bincount(e[:, 0], minlength=len(P)), 1)

    def avg(X):
        X2 = X.reshape(len(X), -1)
        return (np.stack([np.bincount(e[:, 0], X2[e[:, 1], c], len(P)) for c in range(X2.shape[1])], -1) / cnt[:, None]).reshape(X.shape).astype(np.float32)
    return avg


def vnormals(P, F):
    fn = np.cross(P[F[:, 2]] - P[F[:, 0]], P[F[:, -1]] - P[F[:, 1]]) if F.shape[1] == 4 else np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    return unit(np.stack([sum(np.bincount(F[:, i], fn[:, c], len(P)) for i in range(F.shape[1])) for c in range(3)], -1))


# ───────────────────────── parts ─────────────────────────
_ico = {}


def ico(sub):
    """Unit icosphere (vertices, triangles)."""
    if sub not in _ico:
        import bmesh
        b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1); _ico[sub] = (np.array([v.co[:] for v in b.verts], np.float32), [[v.index for v in f.verts] for f in b.faces]); b.free()
    return _ico[sub]


def rock_mesh(r, col, seed=0, facets=16, sub=4, moss=None, sharp=26, hi=.55):
    rng = np.random.RandomState(seed); D, F = ico(sub); r = A([r] * 3 if np.isscalar(r) else r)
    N = unit(rng.normal(size=(facets, 3))); h = rng.uniform(.72, 1.0, facets)
    N = np.vstack([N, unit(np.vstack([np.eye(3), -np.eye(3)]) + rng.uniform(-.25, .25, (6, 3)))]); h = np.append(h, rng.uniform(.85, 1, 6)); tint = rng.uniform(.78, 1.12, len(h)); q = np.maximum(D @ N.T, 1e-3) / h  # 1/radius per plane
    s = np.sort(q, 1); m = np.log(np.exp((q - s[:, -1:]) * sharp).sum(1)) / sharp + s[:, -1]; P = D / m[:, None]
    g = lin(col); edge = np.exp(-(s[:, -1] - s[:, -2]) * 18); f = q.argmax(1); tint = tint[f]
    n = N[f]; P = P * (1 + .025 * noise(P * 5, seed))[:, None]; C = g * tint[:, None] * (.72 + .28 * n[:, 2:3] + .12 * noise(P * 3, seed)[:, None]) * (1 + hi * edge * (P[:, 2] > -.4))[:, None]
    if moss:
        up = sstep(.35, .75, n[:, 2] + .35 * fbm(P * 3, 3, seed)); C = mix(C, lin(moss) * (1 + .3 * noise(P * 9, seed))[:, None], up)
    return (P * r).astype(np.float32), np.clip(C, 0, 1).astype(np.float32), F


class Parts:
    """Accumulates coloured meshes that follow the skeleton."""

    def __init__(self):
        self.P, self.F, self.C, self.U, self.W, self.n, self.flat = [], [], [], [], [], 0, []

    def add(self, P, F, C, bone, emit=0.0, rough=.6, flat=False):
        """bone: a name, or a {bone: weight} dict (from Asset.at)."""
        P = np.asarray(P, np.float32); m = len(P)
        self.P.append(P); self.F += [tuple(int(i) + self.n for i in f) for f in F]; self.flat += [flat] * len(F)
        self.C.append(np.broadcast_to(C, (m, 3)).astype(np.float32))
        self.U.append(np.column_stack([np.broadcast_to(emit, m), np.broadcast_to(rough, m)]).astype(np.float32))
        self.W += [bone if isinstance(bone, dict) else {bone: 1.0}] * m if not isinstance(bone, list) else bone
        self.n += m

    def plate(self, base, dir, nrm, length, width, bone, base_col, tip_col, thick=.18, curl=.25, point=1.0, edge=None, edge_emit=0.0,
              rough=.55, nu=7, nv=7, ridge=.35, wmax=.4):
        """Scale, tuft, leaf, feather or armour plate: domed top, ridge line, coloured rim.
        point 0 rounds the tip, 1 sharpens it. wmax: where along the length it is widest."""
        d = unit(A(dir)); n = A(nrm) - d * float(np.dot(nrm, d)); n = unit(n); s = np.cross(d, n)
        u = np.linspace(0, 1, nu); v = np.linspace(-1, 1, nv); U, V = np.meshgrid(u, v, indexing='ij')
        a = np.clip(U / wmax, 0, 1); b = np.clip((U - wmax) / (1 - wmax), 0, 1)
        prof = np.where(U < wmax, .62 + .38 * np.sin(a * math.pi / 2), (1 - point) * np.sqrt(np.maximum(1 - b ** 2.4, 0)) + point * (1 - b) ** .85)
        prof = np.maximum(prof, .03)
        w = prof * width * .5; dome = (1 - V ** 2) ** .7 * thick * width * (1 - .55 * U)
        dome += ridge * thick * width * np.exp(-(V * 5) ** 2) * (1 - U * .3)
        along = U * length; lift = curl * length * U ** 2
        top = A(base) + along[..., None] * d + (V * w)[..., None] * s + (dome + lift)[..., None] * n
        bot = A(base) + along[..., None] * d * .985 + (V * w * .96)[..., None] * s + (lift - .16 * thick * width)[..., None] * n
        P = np.concatenate([top.reshape(-1, 3), bot.reshape(-1, 3)]); m = nu * nv
        F = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = [i * nv + j, i * nv + j + 1, (i + 1) * nv + j + 1, (i + 1) * nv + j]
                F += [q[::-1], [k + m for k in q]]
        rim = [i * nv for i in range(nu)] + [(nu - 1) * nv + j for j in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + [j for j in range(nv - 2, 0, -1)]
        for x, y in zip(rim, rim[1:] + rim[:1]):
            F.append([x, y, y + m, x + m])
        # winding: s = d x n, so reversed quads face +n; the rim is fixed by the normal recalculation at export
        t = U.reshape(-1); e = np.maximum(sstep(.62, 1, np.abs(V)), sstep(.72, 1, U)).reshape(-1)
        C = mix(lin(base_col), lin(tip_col), t); C = C * (1 + .35 * np.exp(-(V * 4) ** 2).reshape(-1) * .6)[:, None]
        E = np.zeros(m)
        if edge:
            C = mix(C, lin(edge), e); E = e * edge_emit
        self.add(P, F, np.concatenate([C, C * .45]), bone, np.concatenate([E, E * .6]), rough)

    def horn(self, pts, radii, bone, col, tip, sides=12, n=20, rings=0, ringdepth=.12, emit=0.0, tip_emit=None, rough=.5, flat=False, squash=1.0):
        """Tapering tube with optional growth rings: horns, claws, teeth, tendrils. bone may be a list spread along the length."""
        S = spline(np.column_stack([np.asarray(pts, np.float32), radii]), n); P = S[:, :3]; r = np.maximum(S[:, 3], 5e-4)
        T = unit(np.gradient(P, axis=0)); up = A(0, 0, 1) if abs(T[0][2]) < .9 else A(0, 1, 0); N = []
        for t in T:
            up = unit(up - t * float(up @ t)); N.append(up.copy())
        N = np.array(N); B = np.cross(T, N); a = np.linspace(0, 2 * math.pi, sides, endpoint=False); u = np.linspace(0, 1, n)
        rr = r * (1 - ringdepth * (.5 + .5 * np.cos(u * rings * 2 * math.pi)) * (1 - u * .6)) if rings else r
        V = (P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] * squash + np.sin(a)[None, :, None] * B[:, None])).reshape(-1, 3)
        V = np.vstack([V, P[:1], P[-1:] + T[-1:] * r[-1]]); m = n * sides
        F = [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j] for i in range(n - 1) for j in range(sides)]
        F += [[m, (j + 1) % sides, j] for j in range(sides)] + [[m + 1, (n - 1) * sides + j, (n - 1) * sides + (j + 1) % sides] for j in range(sides)]
        t = np.append(np.repeat(u, sides), [0, 1]); C = mix(lin(col), lin(tip), t ** 1.2)
        if rings:
            C = C * (1 - .4 * (.5 + .5 * np.cos(t * rings * 2 * math.pi)))[:, None]
        E = np.full(len(V), emit) if tip_emit is None else mix(np.float32(emit), np.float32(tip_emit), t)
        W = bone
        if isinstance(bone, list):
            W = []
            for x in t:
                q = x * (len(bone) - 1); i = min(int(q), max(len(bone) - 2, 0)); f = q - i
                W.append({bone[i]: 1 - f, bone[min(i + 1, len(bone) - 1)]: f} if len(bone) > 1 else {bone[0]: 1.})
        self.add(V, F, C, W, E, rough, flat)

    def crystal(self, base, dir, h, r, bone, col, tip, emit=.35, sides=6, seed=0):
        """Faceted shard: irregular prism with an off-centre point; flat shaded with a lighter bevel."""
        rng = np.random.RandomState(seed); d = unit(A(dir)); s = unit(np.cross(d, A(.3, .5, .81))); t = np.cross(d, s)
        a = np.linspace(0, 2 * math.pi, sides, endpoint=False) + rng.uniform(-.18, .18, sides)
        ring = lambda z, q: A(base) + d * z + (np.cos(a)[:, None] * s + np.sin(a)[:, None] * t) * (q * (1 + rng.uniform(-.08, .08, sides)))[:, None]
        zs = [(-.12 * h, r * .7), (h * .3, r), (h * (.66 + rng.uniform(-.06, .06)), r * .82)]
        P = np.vstack([ring(z, q) for z, q in zs] + [(A(base) + d * h + s * r * rng.uniform(-.3, .3))[None]])
        c0, c1 = lin(col), lin(tip)
        # each facet gets its own vertices so facets can be tinted separately
        V, F, C, E = [], [], [], []
        for j in range(sides):
            g = .72 + .56 * rng.rand(); k = (j + 1) % sides
            for i in range(2):
                q = [i * sides + j, i * sides + k, (i + 1) * sides + k, (i + 1) * sides + j]; b = len(V)
                V += [P[x] for x in q]; F.append([b, b + 1, b + 2, b + 3])
                C += [mix(c0, c1, x) * g for x in ((0, 0, .5, .5) if i == 0 else (.5, .5, .85, .85))]; E += [emit * .4, emit * .4, emit, emit]
            b = len(V); V += [P[2 * sides + j], P[2 * sides + k], P[-1]]; F.append([b, b + 1, b + 2])
            C += [c1 * g, c1 * g, mix(c1, A(1, 1, 1), .35)]; E += [emit, emit, emit * 1.4]
        self.add(V, F, np.array(C), bone, np.array(E), .18, True)

    def rock(self, c, r, bone, col, seed=0, facets=16, sub=4, moss=None, rot=None, rough=.8, sharp=26, hi=.55):
        """Chiselled boulder: a convex polytope with softly bevelled, lightened edges. r is a radius or three radii."""
        P, C, F = rock_mesh(r, col, seed, facets, sub, moss, sharp, hi)
        if rot is not None:
            P = P @ np.array(Euler([math.radians(a) for a in rot]).to_matrix(), np.float32).T
        self.add(P + A(c), F, C, bone, 0, rough)

    def fan(self, ribs, bones, col, tip, edge=None, emit=0.0, scallop=.18, nu=12, nv=6, ribr=.012, rib_col=None):
        """Webbed fin through rib polylines. bones: one list per rib, spread along it."""
        S = [spline(r, nu) for r in ribs]; u = np.linspace(0, 1, nu)

        def w(bl, x):
            q = x * (len(bl) - 1); i = min(int(q), max(len(bl) - 2, 0)); f = q - i
            return {bl[0]: 1.} if len(bl) == 1 else {bl[i]: 1 - f, bl[i + 1]: f}
        for a in range(len(S) - 1):
            V, C, E, W = [], [], [], []
            for j in range(nv + 1):
                f = j / nv; cut = 1 - scallop * S_(PI * f)
                for i in range(nu):
                    x = u[i] * cut * (nu - 1); k = min(int(x), nu - 2); g = x - k; pa = S[a][k] * (1 - g) + S[a][k + 1] * g; pb = S[a + 1][k] * (1 - g) + S[a + 1][k + 1] * g
                    V.append(pa * (1 - f) + pb * f); c = mix(lin(col), lin(tip), u[i] ** 1.3) * (.82 + .18 * math.cos(TAU * f)); e = 0
                    if edge and u[i] > .8:
                        e = (u[i] - .8) / .2; c = mix(c, lin(edge), e)
                    C.append(c); E.append(e * emit); wa, wb = w(bones[a], u[i]), w(bones[a + 1], u[i]); m = {}
                    for q, z in ((wa, 1 - f), (wb, f)):
                        for b, v in q.items():
                            m[b] = m.get(b, 0) + v * z
                    W.append(m)
            F = [[j * nu + i, j * nu + i + 1, (j + 1) * nu + i + 1, (j + 1) * nu + i] for j in range(nv) for i in range(nu - 1)]
            self.add(V, F, np.array(C), W, np.array(E), .3)
        for r, b in zip(ribs, bones):
            self.horn(r, list(np.linspace(ribr, ribr * .25, len(r))), b, rib_col or col, tip, sides=7, n=nu)

    def eye(self, c, look, r, bone, iris, iris2, sclera='#f6efe0', pupil='#120d10', slit=1.0, iris_r=.62, pupil_r=.3, lid=None, lid_col=None, emit=.0,
            up=(0, 0, 1), lidded=.0):
        """Eyeball with painted iris and glints, plus rotating lid shells when lid=(upper_bone, lower_bone)."""
        d = unit(A(look)); s = unit(np.cross(A(up), d)); t = np.cross(d, s); th = np.concatenate([[0.0], np.linspace(.06, 1.0, 26), np.linspace(1.15, 2.4, 6)]); sd = 40
        a = np.linspace(0, 2 * math.pi, sd, endpoint=False); V, C, E = [], [], []
        i0, i1, sc, pu = lin(iris), lin(iris2), lin(sclera), lin(pupil); T = math.asin(min(iris_r, .99)); pT = math.asin(pupil_r)
        for x in th:
            for y in a:
                p = d * math.cos(x) + (s * math.cos(y) + t * math.sin(y)) * math.sin(x); V.append(A(c) + p * r)
                sx, sy = math.sin(x) * math.cos(y), math.sin(x) * math.sin(y); q = math.hypot(sx / slit, sy)
                if x < T:
                    f = x / T; col = mix(i1, i0, sstep(.25, .9, f)) * (1.15 - .5 * max(sy / iris_r, 0)) * (1 + .22 * math.sin(y * 9) * f)
                    col = mix(col, pu, sstep(.84, 1, f)); g = emit * (1 - f)
                    pk = sstep(math.sin(pT) * 1.12, math.sin(pT) * .92, q); col = mix(col, pu, pk); g *= 1 - pk
                else:
                    col = sc * (1 - .35 * sstep(T, 1.5, x)); g = 0
                V[-1] = V[-1].astype(np.float32); C.append(col); E.append(g)
        F = [[i * sd + j, i * sd + (j + 1) % sd, (i + 1) * sd + (j + 1) % sd, (i + 1) * sd + j] for i in range(len(th) - 1) for j in range(sd)]
        self.add(V, F, np.array(C), bone, np.array(E), .08)
        for gx, gy, gr in ((-.3, .38, .17), (.26, -.24, .08)):
            g = unit(d + s * gx + t * gy); q = np.cross(g, t); q = unit(q); w = np.cross(g, q); z = np.linspace(0, 2 * math.pi, 14, endpoint=False)
            P = np.vstack([A(c) + g * r * 1.025, A(c) + g * r * 1.008 + (np.cos(z)[:, None] * q + np.sin(z)[:, None] * w) * r * gr])
            self.add(P, [[0, 1 + i, 1 + (i + 1) % 14] for i in range(14)], A(1, 1, 1), bone, .9, .1)
        if lid:
            lc = lin(lid_col)
            for b, sg, op in ((lid[0], 1, 62 - lidded * 40), (lid[1], -1, 66)):
                # half shell whose rim sits op degrees off the look axis; bones rotate about s to close it
                m, k = 9, 24; V, C = [], []
                for i in range(m):
                    e = math.radians(op) + (math.pi * .92 - math.radians(op)) * i / (m - 1)
                    for j in range(k):
                        z = -math.pi / 2 + math.pi * j / (k - 1)
                        p = s * math.sin(z) + math.cos(z) * (d * math.cos(e) + t * sg * math.sin(e))
                        V.append(A(c) + p * r * (1.1 if i else 1.17)); C.append(lc * (.62 if i == 0 else .95))
                F = [[i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j] for i in range(m - 1) for j in range(k - 1)]
                self.add(V, F, np.array(C), b, 0, .6)
        return s


# ───────────────────────── asset assembly ─────────────────────────
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mesh(name, P, F, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P).tolist(), [], [list(map(int, f)) for f in F] if not isinstance(F, np.ndarray) else F.tolist()); me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o


def color_attr(o, name, C):
    a = o.data.color_attributes.new(name, 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.column_stack([C, np.ones(len(C))]).astype(np.float32).ravel())
    o.data.color_attributes.active_color = a
    return a


def verts(o):
    v = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)


def select(*obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]


def emit_mat(name, attr):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = attr; e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(a.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], u.inputs[0]); return m


class Asset:
    def __init__(self, name, sculpt, bones, tris=14000, tex=2048, soft=.03, csoft=.012):
        self.name, self.S, self.bones, self.tris, self.tex, self.soft, self.csoft = name, sculpt, bones, tris, tex, soft, csoft
        self.parts = Parts()

    def at(self, p):
        """Skin weights at a surface point, for parts that ride on the body."""
        n, w = self.S.weights(np.atleast_2d(A(p)), self.soft); return {n[i]: float(w[0, i]) for i in range(len(n)) if w[0, i] > 0}

    def sculpt(self, disp=None, paint=None):
        """disp(P, N) -> offset along the normal. paint(P, N, C) -> (C, rough, emit). P is the undisplaced position."""
        P, Q = self.S.mesh(); avg = neighbours(P, Q); P = P * .4 + avg(P) * .6; N = vnormals(P, Q)
        P0 = P
        if disp:
            P = P + N * np.asarray(disp(P, N), np.float32)[:, None]
        # cavity/edge signal: position against its blurred neighbourhood, at two scales
        cav = 0
        L = P; N2 = vnormals(P, Q)
        for it in range(14):
            L = avg(L)
            if it in (3, 13):
                cav = cav + ((P - L) * N2).sum(1) / self.S.res * (.9 if it == 3 else .35)
        C = self.S.colors(P0, self.csoft); rough = np.full(len(P), .62, np.float32); em = np.zeros(len(P), np.float32)
        if paint:
            C, rough, em = paint(P0, N, C)
        c = np.clip(cav, -1.2, 1.2)[:, None]
        C = np.where(c > 0, C + (C * 1.1 + .05 - C) * 0 + C * c * .55 + .03 * c, C * np.exp(c * 1.25))
        C = C * (1 + .04 * fbm(P0 * (9 / max(self.S.res * 200, .3)), 3, 5))[:, None] * (1 + .16 * N[:, 2:3])
        self.hi = (P, Q, np.clip(C, 0, 1).astype(np.float32), np.clip(rough, .05, 1), np.clip(em, 0, 1))
        return self

    def build(self):
        P, Q, C, R, E = self.hi; sc = bpy.context.scene
        hi = make_mesh(self.name + '_high', P, Q); color_attr(hi, 'Col', C); color_attr(hi, 'Mat', np.column_stack([R, E, R * 0]))
        low = hi.copy(); low.data = hi.data.copy(); low.name = 'body'; sc.collection.objects.link(low); low.data.color_attributes.remove(low.data.color_attributes['Mat']); low.data.color_attributes.remove(low.data.color_attributes['Col'])
        select(low); m = low.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, self.tris / (len(Q) * 2)); bpy.ops.object.modifier_apply(modifier='d')
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=.004)
        bpy.ops.object.mode_set(mode='OBJECT'); low.data.polygons.foreach_set('use_smooth', [True] * len(low.data.polygons))
        parts = self._parts_object()
        self._bake(hi, low, parts); bpy.data.objects.remove(hi)
        arm = self._armature(); self._skin(low, arm); parent(parts, arm)
        self.arm, self.low, self.po = arm, low, parts
        return self

    def _parts_object(self):
        p = self.parts
        if not p.P:
            return None
        o = make_mesh('parts', np.vstack(p.P), p.F); C = np.vstack(p.C); U = np.vstack(p.U)
        select(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        o.data.polygons.foreach_set('use_smooth', [not f for f in p.flat])
        color_attr(o, 'Col', np.clip(C, 0, 1)); uv = o.data.uv_layers.new(name='UVMap'); li = np.empty(len(o.data.loops), np.int32); o.data.loops.foreach_get('vertex_index', li)
        u = U[li]; u[:, 1] = 1 - u[:, 1]  # glTF flips V
        uv.data.foreach_set('uv', u.ravel())
        for b in sorted({b for w in p.W for b in w}):
            g = o.vertex_groups.new(name=b)
            by = {}
            for i, w in enumerate(p.W):
                if w.get(b, 0) > .001:
                    by.setdefault(round(w[b], 4), []).append(i)
            for w, ix in by.items():
                g.add(ix, w, 'REPLACE')
        # bake ambient occlusion straight into the vertex colours, later, once the body exists
        m = bpy.data.materials.new('parts'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'
        nt.links.new(a.outputs[0], b.inputs['Base Color']); nt.links.new(a.outputs[0], b.inputs['Emission Color'])
        uvn = nt.nodes.new('ShaderNodeUVMap'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvn.outputs[0], sp.inputs[0]); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 3
        nt.links.new(sp.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Emission Strength']); b.inputs['Roughness'].default_value = .5
        o.data.materials.append(m); return o

    def _bake(self, hi, low, parts):
        sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 1; sc.render.bake.margin = 12
        if sc.world is None:
            sc.world = bpy.data.worlds.new('w')
        m = bpy.data.materials.new('body'); m.use_nodes = True; nt = m.node_tree; low.data.materials.clear(); low.data.materials.append(m); tn = nt.nodes.new('ShaderNodeTexImage')
        ims = {}; ext = float((verts(hi).max(0) - verts(hi).min(0)).max())

        def bake(key, kind, srgb, s2a, samples=1, **kw):
            im = bpy.data.images.new(f'{self.name}_{key}', self.tex, self.tex, alpha=False, float_buffer=False); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
            tn.image = im; nt.nodes.active = tn; sc.cycles.samples = samples; select(*([hi, low] if s2a else [low]))
            bpy.ops.object.bake(type=kind, use_selected_to_active=s2a, cage_extrusion=ext * .02, max_ray_distance=ext * .05, margin=12, **kw); ims[key] = im
        if parts:
            parts.hide_render = True
        hi.data.materials.clear(); hi.data.materials.append(emit_mat('c', 'Col')); bake('albedo', 'EMIT', True, True)
        hi.data.materials[0] = emit_mat('m', 'Mat'); bake('mat', 'EMIT', False, True); bake('normal', 'NORMAL', False, True)
        hi.hide_render = True
        if parts:
            parts.hide_render = False
        bake('ao', 'AO', False, False, 48)
        if parts:
            sc.cycles.samples = 32; C = parts.data.color_attributes['Col']; col = np.empty(len(parts.data.vertices) * 4, np.float32); C.data.foreach_get('color', col)
            ao = parts.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); parts.data.color_attributes.active_color = ao; select(parts); bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
            a = np.empty_like(col); ao.data.foreach_get('color', a); col = col.reshape(-1, 4); a = np.clip(a.reshape(-1, 4)[:, :1] * 1.15, 0, 1)
            em = np.vstack(self.parts.U)[:, :1]; col[:, :3] *= np.maximum(.22 + .78 * a, em); C.data.foreach_set('color', col.ravel()); parts.data.color_attributes.remove(ao); parts.data.color_attributes.active_color = parts.data.color_attributes['Col']
        px = lambda k: np.array(ims[k].pixels[:], np.float32).reshape(-1, 4)
        mat, ao = px('mat'), px('ao')[:, 0]; al = px('albedo')
        # painted occlusion: crevices go warm and saturated rather than grey
        sh = np.clip(ao * 1.1, 0, 1)[:, None]; al[:, :3] = al[:, :3] * (np.array([.52, .42, .46]) * (1 - sh) + sh); ims['albedo'].pixels.foreach_set(al.ravel())
        orm = np.column_stack([ao, mat[:, 0], mat[:, 1], np.ones(len(ao))]).astype(np.float32)
        om = bpy.data.images.new(f'{self.name}_orm', self.tex, self.tex, alpha=False); om.colorspace_settings.name = 'Non-Color'; om.pixels.foreach_set(orm.ravel()); ims['orm'] = om
        d = os.path.join(GAME, self.sub); os.makedirs(d, exist_ok=True)
        for k in ('albedo', 'normal', 'orm'):
            im = ims[k]; im.filepath_raw = os.path.join(d, f'{self.name}_{k}.png'); im.file_format = 'PNG'; im.save(); im.filepath = im.filepath_raw
        nt.nodes.remove(tn); b = nt.nodes['Principled BSDF']
        t = {k: nt.nodes.new('ShaderNodeTexImage') for k in ('albedo', 'normal', 'orm')}
        for k in t:
            t[k].image = ims[k]
        nm = nt.nodes.new('ShaderNodeNormalMap'); sp = nt.nodes.new('ShaderNodeSeparateColor'); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 3
        L = nt.links.new; L(t['albedo'].outputs[0], b.inputs['Base Color']); L(t['albedo'].outputs[0], b.inputs['Emission Color']); L(t['normal'].outputs[0], nm.inputs['Color']); L(nm.outputs[0], b.inputs['Normal'])
        L(t['orm'].outputs[0], sp.inputs[0]); L(sp.outputs[1], b.inputs['Roughness']); L(sp.outputs[2], mu.inputs[0]); L(mu.outputs[0], b.inputs['Emission Strength'])

    sub = 'creatures'

    def _armature(self):
        ar = bpy.data.armatures.new('rig'); o = bpy.data.objects.new('rig', ar); bpy.context.scene.collection.objects.link(o); select(o); bpy.ops.object.mode_set(mode='EDIT')
        for n, (h, t, p) in self.bones.items():
            b = ar.edit_bones.new(n); b.head = h; b.tail = t
            if p:
                b.parent = ar.edit_bones[p]
        bpy.ops.object.mode_set(mode='OBJECT'); return o

    def _skin(self, low, arm):
        names, W = self.S.weights(verts(low), self.soft)
        for i, n in enumerate(names):
            assert n in self.bones, f'{self.name}: primitive uses unknown bone {n}'
            g = low.vertex_groups.new(name=n)
            q = np.round(W[:, i], 2)
            for w in np.unique(q):
                if w > 0:
                    g.add(np.where(q == w)[0].tolist(), float(w), 'REPLACE')
        parent(low, arm)

    def export(self):
        os.makedirs(BLEND, exist_ok=True); d = os.path.join(GAME, self.sub); self.arm.animation_data.action = None
        for b in self.arm.pose.bones:
            b.matrix_basis = Matrix()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, self.name + '.blend'), compress=True)
        select(*[o for o in (self.low, self.po, self.arm) if o])
        bpy.ops.export_scene.gltf(filepath=os.path.join(d, self.name + '.glb'), export_format='GLB', use_selection=True, export_image_format='NONE', export_materials='EXPORT',
                                  export_vertex_color='ACTIVE', export_animation_mode='ACTIONS', export_force_sampling=False, export_optimize_animation_size=False, export_yup=True, export_tangents=False)
        print(f'EXPORT {self.name}: {sum(len(o.data.polygons) for o in (self.low, self.po) if o)} faces, {len(self.arm.data.bones)} bones, {len(bpy.data.actions)} actions')


def parent(o, arm):
    if o:
        o.parent = arm; o.modifiers.new('Armature', 'ARMATURE').object = arm


# ───────────────────────── animation ─────────────────────────
S_, C_, PI = math.sin, math.cos, math.pi
TAU = 2 * PI


def ease(t):
    t = min(max(t, 0), 1); return t * t * (3 - 2 * t)


def keys(t, *kv):
    """Eased interpolation through (time, value) pairs."""
    if t <= kv[0][0]:
        return kv[0][1]
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t <= b:
            return x + (y - x) * ease((t - a) / (b - a))
    return kv[-1][1]


class Pose:
    """One frame. rot() takes degrees about model axes: x pitches the nose DOWN when positive, y rolls, z yaws left."""

    def __init__(self, rig):
        self.r = rig; self.q, self.l, self.s = {}, {}, {}; self.legs = []

    def rot(self, b, x=0, y=0, z=0):
        q = Euler((math.radians(x), math.radians(y), math.radians(z)), 'YXZ').to_quaternion(); self.q[b] = q @ self.q[b] if b in self.q else q; return self

    def mv(self, b, x=0, y=0, z=0):
        self.l[b] = self.l.get(b, Vector()) + Vector((x, y, z)); return self

    def scl(self, b, x=1, y=None, z=None):
        """Bone-local scale."""
        self.s[b] = Vector((x, x if y is None else y, x if z is None else z)); return self

    def lr(self, b, x=0, y=0, z=0):
        """Mirrored rotation on both sides; b without suffix."""
        return self.rot(b + '.L', x, y, z).rot(b + '.R', x, -y, -z)

    def wave(self, bones, amp, phase, lag=.7, axis='z', grow=1.0, off=0):
        for i, b in enumerate(bones):
            self.rot(b, **{axis: off + amp * S_(phase - i * lag) * (1 + (grow - 1) * i / max(len(bones) - 1, 1))})
        return self

    def ik(self, chain, dx=0, dy=0, dz=0, pitch=0, world=True):
        """Plant (upper, lower, foot): foot joint at rest + offset, sole kept level plus pitch."""
        self.legs.append((chain, Vector((dx, dy, dz)), pitch, world)); return self

    def solve(self):
        rg = self.r; D, H = {}, {}
        legs = {c[0]: (c, o, p, w) for c, o, p, w in self.legs}; done = {}
        for b in rg.order:
            p = rg.parent[b]; Dp = D[p] if p else Quaternion(); hp = H[p] if p else Vector(); rh = rg.head[b] - (rg.head[p] if p else Vector())
            sp = self.s.get(p); H[b] = hp + Dp @ (rh + self.l.get(b, Vector()))
            if b in legs:
                (u, lo, f), o, pitch, world = legs[b]; T = rg.head[f] + o if world else hp + Dp @ (rg.head[f] + o - rg.head[p])
                a, c = rg.head[lo] - rg.head[u], rg.head[f] - rg.head[lo]; l1, l2 = a.length, c.length; v = T - H[b]; d = min(max(v.length, abs(l1 - l2) * 1.02), (l1 + l2) * .9995); vn = v.normalized()
                rest = rg.head[f] - rg.head[u]; pole = a - rest * (a.dot(rest) / rest.length_squared)
                if pole.length < 1e-3:
                    pole = Vector((0, -1, 0))
                pole = Dp @ pole; pole = (pole - vn * pole.dot(vn)).normalized(); ca = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d); k = H[b] + vn * (l1 * ca) + pole * (l1 * math.sqrt(max(1 - ca * ca, 0))); e = H[b] + vn * d
                g1 = (Dp @ a).rotation_difference(k - H[b]) @ Dp; g2 = (g1 @ c).rotation_difference(e - k) @ g1
                done[u] = Dp.inverted() @ g1; done[lo] = g1.inverted() @ g2; yaw = self.q.get(f, Quaternion())
                done[f] = g2.inverted() @ (yaw @ Quaternion((1, 0, 0), math.radians(pitch))) if world else yaw @ Quaternion((1, 0, 0), math.radians(pitch))
            if b in done:
                self.q[b] = done[b]
            D[b] = Dp @ self.q.get(b, Quaternion())
        return self


class Rig:
    def __init__(self, arm, fps=30, exaggerate=None):
        """exaggerate: {bone: scale} held through every animation, for cartoon proportions."""
        self.exa = exaggerate or {}; self.arm, self.fps = arm, fps; self.order = [b.name for b in arm.data.bones]; self.parent = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}
        self.head = {b.name: b.head_local.copy() for b in arm.data.bones}; self.rest = {b.name: b.matrix_local.to_quaternion() for b in arm.data.bones}
        done, o = set(), []
        while len(o) < len(self.order):
            for b in self.order:
                if b not in done and (self.parent[b] is None or self.parent[b] in done):
                    o.append(b); done.add(b)
        self.order = o; arm.animation_data_create()

    def anim(self, name, dur, fn):
        """fn(pose, t) with t in 0..1 over dur seconds. Loops when the name ends in -loop (Godot import hint)."""
        n = max(int(round(dur * self.fps)), 2); act = bpy.data.actions.new(name); act.use_fake_user = True; self.arm.animation_data.action = act
        T = np.arange(n + 1, dtype=np.float32); ch = {b: np.zeros((n + 1, 10), np.float32) for b in self.order}; prev = {}
        for i in range(n + 1):
            p = Pose(self); fn(p, i / n); p.solve()
            for b, k in self.exa.items():
                p.s[b] = p.s.get(b, Vector((1, 1, 1))) * k
            for b in self.order:
                R = self.rest[b]; q = R.inverted() @ p.q.get(b, Quaternion()) @ R; l = R.inverted() @ p.l.get(b, Vector()); s = p.s.get(b, Vector((1, 1, 1)))
                if b in prev and prev[b].dot(q) < 0:
                    q.negate()
                prev[b] = q; ch[b][i] = (*q, *l, *s)
        for b in self.order:
            c = ch[b]
            for path, a, w, d in (('rotation_quaternion', 0, 4, (1, 0, 0, 0)), ('location', 4, 3, (0, 0, 0)), ('scale', 7, 3, (1, 1, 1))):
                if path != 'rotation_quaternion' and np.allclose(c[:, a:a + w], d, atol=1e-5):
                    continue
                for j in range(w):
                    fc = act.fcurve_ensure_for_datablock(self.arm, f'pose.bones["{b}"].{path}', index=j, group_name=b); k = fc.keyframe_points; k.add(n + 1)
                    k.foreach_set('co', np.column_stack([T, c[:, a + j]]).ravel()); k.foreach_set('interpolation', [1] * (n + 1)); fc.update()
        for pb in self.arm.pose.bones:
            pb.rotation_mode = 'QUATERNION'
        return act


def gait(p, t, legs, stride, lift, duty=.6, body=None, toe=18):
    """legs: [(chain, phase)]. Feet slide back on the ground for `duty` of the cycle, then swing forward in an arc."""
    for ch, ph in legs:
        x = (t + ph) % 1
        if x < duty:
            u = x / duty; p.ik(ch, 0, (-.5 + u) * stride, 0, keys(u, (0, -toe * .5), (.2, 0), (.7, 0), (1, toe)))
        else:
            u = (x - duty) / (1 - duty); p.ik(ch, 0, (.5 - ease(u)) * stride, S_(u * PI) * lift, keys(u, (0, toe), (.4, toe * 1.4), (1, -toe * .5)))


# ───────────────────────── previews ─────────────────────────
def studio(target, size, res=(720, 720), az=35, el=14, ground=True):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.render.resolution_x, sc.render.resolution_y = res
    if not sc.world:
        sc.world = bpy.data.worlds.new('w')
    sc.world.use_nodes = True; bg = sc.world.node_tree.nodes.get('Background')
    if bg:
        bg.inputs[0].default_value = (.32, .4, .5, 1); bg.inputs[1].default_value = .8
    if 'cam' not in bpy.data.objects:
        for n, rot, e, c in (('key', (50, 0, -40), 4, (1, .93, .82)), ('rim', (60, 0, 150), 3, (.6, .8, 1))):
            l = bpy.data.lights.new(n, 'SUN'); l.energy = e; l.color = c; l.angle = .1; o = bpy.data.objects.new(n, l); o.rotation_euler = [math.radians(a) for a in rot]; sc.collection.objects.link(o)
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); cam.data.lens = 60; sc.camera = cam
        if ground:
            g = make_mesh('ground', [(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [(0, 1, 2, 3)]); m = bpy.data.materials.new('g'); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.12, .14, .15, 1); g.data.materials.append(m)
    cam = bpy.data.objects['cam']; a, e = math.radians(az), math.radians(el); T = Vector(target); d = Vector((S_(a) * C_(e), -C_(a) * C_(e), S_(e)))
    cam.location = T + d * size * 2.1; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()


def shots(asset, target, size, frames, name=None, az=35):
    """Contact sheet: frames = [(action, t, azimuth?)]. One row of up to 4."""
    ims = []; os.makedirs(PREVIEW, exist_ok=True); tmp = os.path.join(PREVIEW, f'_{asset.name}.png'); sc = bpy.context.scene
    for f in frames:
        act = bpy.data.actions[f[0]] if f[0] else None; asset.arm.animation_data.action = act
        if act:
            asset.arm.animation_data.action_slot = act.slots[0]; sc.frame_set(int(round(act.frame_range[1] * f[1])))
        studio(target, size, (560, 560), f[2] if len(f) > 2 else az); sc.render.filepath = tmp; sc.render.image_settings.file_format = 'PNG'; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False); ims.append(np.array(im.pixels[:], np.float32).reshape(560, 560, 4)); bpy.data.images.remove(im)
    while len(ims) % 4 and len(ims) > 4:
        ims.append(np.zeros((560, 560, 4), np.float32))
    rows = [np.hstack(ims[i:i + 4]) for i in range(0, len(ims), 4)]; sheet = np.vstack(rows[::-1]); out = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0]); out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(PREVIEW, (name or asset.name) + '.png'); out.file_format = 'PNG'; out.save(); os.remove(tmp)


def quad_legs(front, hind):
    """Leg bones from left-side joint lists [hip, knee, ankle, toe]; returns bones for both sides."""
    b = {}
    for tag, par, J in (('f', 'chest', front), ('h', 'hips', hind)):
        for s, m in (('.L', 1), ('.R', -1)):
            q = [(m * x, y, z) for x, y, z in J]
            b[tag + 'U' + s] = (q[0], q[1], par); b[tag + 'L' + s] = (q[1], q[2], tag + 'U' + s); b[tag + 'F' + s] = (q[2], q[3], tag + 'L' + s)
    return b


def leg(tag, s):
    return (f'{tag}U.{s}', f'{tag}L.{s}', f'{tag}F.{s}')


ALL4 = [leg(t, s) for t in 'fh' for s in 'LR']
LEGS2 = [leg('h', s) for s in 'LR']


def eyes(asset, c, look, r, **kw):
    """Mirrored pair on the head with animated lids. Bones lidU/lidD.L/R must exist (see lid_bones)."""
    asset.eye_axes = {}
    for s, m in (('L', 1), ('R', -1)):
        k = dict(kw); k['lid'] = (f'lidU.{s}', f'lidD.{s}') if kw.get('lid_col') else None
        d = (m * look[0], look[1], look[2]); ax = asset.parts.eye((m * c[0], c[1], c[2]), d, r, 'head', **k); asset.eye_axes[s] = (Vector(ax.tolist()), Vector(unit(A(d)).tolist()))


def lid_bones(c, r):
    return {f'lid{u}.{s}': ((m * c[0], c[1], c[2]), (m * c[0], c[1] - r, c[2]), 'head') for u in 'UD' for s, m in (('L', 1), ('R', -1))}


def lids(p, axes, close=0.0, low=0.0, mad=0.0):
    """close/low 0..1 for upper/lower lids; mad tilts the brow: positive angry, negative worried."""
    for s, (ax, d) in axes.items():
        sg = 1 if s == 'L' else -1
        p.q['lidU.' + s] = Quaternion(ax, math.radians(close * 76)) @ Quaternion(d, math.radians(mad * sg)); p.q['lidD.' + s] = Quaternion(ax, math.radians(-low * 54))


def blink(t, at, w=.035):
    return max(0, 1 - abs(t - at) / w) ** .6 if abs(t - at) < w else 0.0
