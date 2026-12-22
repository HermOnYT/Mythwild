"""Environment kit: trees, plants, rocks, ruins, village props. One GLB per asset, all in art/blend/env.blend.
Meshes use vertex colour ('parts') or the painted leaf atlas ('leaf': COLOR = brightness, hue shift, wind phase)."""
import os, sys; sys.path.insert(0, os.path.dirname(__file__))
from mw import *
import bmesh

clear(); OUT = os.path.join(GAME, 'env'); os.makedirs(OUT, exist_ok=True); made = []; rng = np.random.RandomState(7); U3 = lambda: unit(rng.normal(size=3))


def leaf_atlas(name, n, shape, L0, seed):
    """Paint a clump of overlapping leaves with alpha; greyscale, tinted in the shader."""
    S = 512; g = np.random.RandomState(seed); y, x = np.mgrid[0:S, 0:S].astype(np.float32) / S * 2 - 1; c = np.zeros((S, S, 4), np.float32); c[..., :3] = .55
    for i in range(n):
        r = .62 * math.sqrt(g.rand()) * (1 - i / n * .35); a = g.rand() * TAU; px, py = r * C_(a), r * S_(a); d = a + g.normal() * .7; L = L0 * g.uniform(.8, 1.2); w = L * shape
        u = ((x - px) * C_(d) + (y - py) * S_(d)) / L; v = (-(x - px) * S_(d) + (y - py) * C_(d)) / w; prof = np.sqrt(np.clip(1 - np.abs(u) ** 1.7, 0, 1)) * (1 - .35 * u); m = (np.abs(u) < 1) * (np.abs(v) < prof)
        sh = (.62 + .38 * i / n) * (.88 + .24 * (v > 0)) * (1 - .22 * np.exp(-(v * 9) ** 2)) * (1 + .15 * u) * (1 - .3 * (np.abs(v) > prof * .86)); c[m] = np.stack([sh[m]] * 3 + [np.ones(m.sum())], -1)
    im = bpy.data.images.new(name, S, S, alpha=True); im.pixels.foreach_set(np.clip(c, 0, 1).astype(np.float32).ravel()); im.filepath_raw = os.path.join(OUT, name + '.png'); im.file_format = 'PNG'; im.save(); return im


ATLAS = leaf_atlas('leaf_broad', 52, .42, .27, 1); leaf_atlas('leaf_round', 60, .72, .19, 2)
LM = bpy.data.materials.new('leaf'); LM.use_nodes = True; _t = LM.node_tree.nodes.new('ShaderNodeTexImage'); _t.image = ATLAS; _b = LM.node_tree.nodes['Principled BSDF']; _v = LM.node_tree.nodes.new('ShaderNodeMix'); _v.data_type = 'RGBA'; _v.blend_type = 'MULTIPLY'; _v.inputs[0].default_value = 1; _v.inputs[7].default_value = (.25, .55, .12, 1)
LM.node_tree.links.new(_t.outputs[0], _v.inputs[6]); LM.node_tree.links.new(_v.outputs[2], _b.inputs['Base Color']); LM.node_tree.links.new(_t.outputs[1], _b.inputs['Alpha'])


class K(Parts):
    """Parts without a skeleton, plus carpentry and foliage cards."""
    def __init__(s): super().__init__(); s.q = []

    def box(s, c, half, col, rot=(0, 0, 0), bev=.03, tint=.1, emit=0, rough=.8):
        h = A(half); bev = min(bev, h.min() * .8); pts = []
        for i in range(8):
            sg = A(1 if i & 1 else -1, 1 if i & 2 else -1, 1 if i & 4 else -1)
            for a in range(3):
                q = h - bev; q[a] = h[a]; pts.append(sg * q)
        b = bmesh.new(); [b.verts.new(p) for p in pts]; bmesh.ops.convex_hull(b, input=b.verts[:]); b.normal_update(); bmesh.ops.dissolve_limit(b, angle_limit=.02, verts=b.verts[:], edges=b.edges[:]); b.verts.index_update()
        P = np.array([v.co[:] for v in b.verts], np.float32); F = [[v.index for v in f.verts] for f in b.faces]; b.free(); R = np.array(Euler([math.radians(x) for x in rot], 'XYZ').to_matrix(), np.float32); V, G, C = [], [], []
        for f in F:  # split faces so bevels can catch a lighter paint stroke
            n = unit(np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]])); edge = np.abs(n).max() < .95; k = (1.32 if edge else 1) * (1 + tint * rng.uniform(-1, 1)) * (.82 + .18 * (n @ R.T)[2]); G.append(list(range(len(V), len(V) + len(f)))); V += [P[i] for i in f]; C += [lin(col) * k] * len(f)
        s.add(np.array(V) @ R.T + A(c), G, np.clip(np.array(C), 0, 1), 'x', emit, rough, True)

    def beam(s, a, b, w, h, col, **kw):
        a, b = A(a), A(b); d = b - a; e = Vector(d.tolist()).to_track_quat('X', 'Z').to_euler(); s.box((a + b) / 2, (np.linalg.norm(d) / 2, w / 2, h / 2), col, [math.degrees(x) for x in e], **kw)

    def disc(s, c, prof, col, tip, sides=28, wob=.0, spots=None, seed=0, n=(0, 0, 1), rough=.5, emit=0):
        """Lathe: prof = [(radius, height)] from centre outwards and under."""
        n = unit(A(n)); q = unit(np.cross(n, A(.2, 1, .1))); w = np.cross(n, q); a = np.linspace(0, TAU, sides, endpoint=False); V, C = [], []
        for i, (r, h) in enumerate(prof):
            k = i / (len(prof) - 1)
            for x in a:
                z = 1 + wob * noise(A(C_(x) * 1.3, S_(x) * 1.3, seed)[None])[0]; V.append(A(c) + n * h + (q * C_(x) + w * S_(x)) * r * z); col_ = mix(lin(col), lin(tip), k)
                if spots and noise(A(C_(x) * r * 3.1, S_(x) * r * 3.1, seed + 9)[None], 3)[0] > .32:
                    col_ = lin(spots)
                C.append(col_ * (1 + .12 * C_(x * sides / 4)))
        s.add(V, [[i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j] for i in range(len(prof) - 1) for j in range(sides)], np.array(C), 'x', emit, rough)

    def cards(s, blobs, per, size, centre, hue=.0):
        for c, r in blobs:
            c = A(c); r3 = A([r] * 3 if np.isscalar(r) else r); n = int(per * r3.mean() ** 2)
            for i in range(n):
                z = 1 - 1.75 * (i + .5) / n; q = math.sqrt(max(1 - z * z, 0)); a = i * 2.39996 + rng.rand(); d = A(C_(a) * q, S_(a) * q, z); p = c + d * r3 * rng.uniform(.74, 1.04); f = unit(d + U3() * .75); u = unit(np.cross(f, U3())); v = np.cross(f, u); k = size * rng.uniform(.8, 1.25) / 2
                N = unit(d * .8 + unit(p - A(centre)) * .5 + A(0, 0, .25)); br = np.clip(.62 + .26 * d[2] + .18 * (p[2] - A(centre)[2]) / 3 + .06 * rng.normal(), .35, 1.05); s.q.append(([p - u * k - v * k, p + u * k - v * k, p + u * k + v * k, p - u * k + v * k], N, (br, np.clip(.5 + hue + .22 * rng.normal(), 0, 1), rng.rand())))


def emit(name, k, ao=True):
    h = Asset.__new__(Asset); h.parts = k; o = h._parts_object(); sc = bpy.context.scene; obs = []
    if o:
        o.name = name; o.vertex_groups.clear(); obs.append(o)
        if ao:
            sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.world = sc.world or bpy.data.worlds.new('w'); C = o.data.color_attributes['Col']; n = len(o.data.vertices) * 4; col = np.empty(n, np.float32); C.data.foreach_get('color', col); at = o.data.color_attributes.new('AO', 'FLOAT_COLOR', 'POINT'); o.data.color_attributes.active_color = at; select(o); bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')
            a = np.empty(n, np.float32); at.data.foreach_get('color', a); col = col.reshape(-1, 4); em = np.vstack(k.U)[:, :1]; col[:, :3] *= np.maximum(.35 + .65 * np.clip(a.reshape(-1, 4)[:, :1] * 1.2, 0, 1), em); C.data.foreach_set('color', col.ravel()); o.data.color_attributes.remove(at); o.data.color_attributes.active_color = o.data.color_attributes['Col']
    if k.q:
        P = np.array([p for q in k.q for p in q[0]], np.float32); N = np.repeat([q[1] for q in k.q], 4, 0); C = np.repeat([q[2] for q in k.q], 4, 0).astype(np.float32); l = make_mesh(name + '_leaf', P, np.arange(len(P)).reshape(-1, 4)); color_attr(l, 'Col', C); l.data.uv_layers.new(name='UVMap').data.foreach_set('uv', np.tile([0, 0, 1, 0, 1, 1, 0, 1], len(k.q)).astype(np.float32)); l.data.normals_split_custom_set_from_vertices(N.tolist()); l.data.materials.append(LM); obs.append(l)
    select(*obs); bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name + '.glb'), export_format='GLB', use_selection=True, export_image_format='NONE', export_vertex_color='ACTIVE', export_animations=False, export_yup=True)
    for q in obs:
        q.hide_render = True; q.hide_set(True)
    made.append((name, obs)); print('EXPORT', name, sum(len(q.data.polygons) for q in obs))


def trunk(k, pts, r, col, tip, roots=5, spread=1.0, sides=14, rings=0):
    k.horn(pts, r, 'x', col, tip, sides=sides, n=26, rings=rings, ringdepth=.05, rough=.9); a0 = rng.rand() * TAU
    for i in range(roots):
        a = a0 + TAU * i / roots + rng.normal() * .2; d = A(C_(a), S_(a), 0); q = r[0] * spread; k.horn([A(pts[0]) + d * r[0] * .35 + A(0, 0, r[0] * 3.0), A(pts[0]) + d * q * 1.0 + A(0, 0, r[0] * .9), A(pts[0]) + d * q * 2.0 + A(0, 0, .02), A(pts[0]) + d * q * 3.2 - A(0, 0, .22)], [r[0] * .30, r[0] * .46, r[0] * .28, .02], 'x', col, tip, sides=9, n=12, rough=.9)


def limb_(k, a, b, r, col, tip):
    a, b = A(a), A(b); m = (a + b) / 2 + A(0, 0, -.12 * np.linalg.norm(b - a)) + U3() * .12; k.horn([a, m, b], [r, r * .7, r * .25], 'x', col, tip, sides=8, n=10, rough=.9)


for v in range(2):  # broad storybook oak
    k = K(); rng.seed(20 + v); H = 6.2 + v; T = [(0, 0, -.3), (.12, .05, 1.4), (-.15 + .3 * v, .1, 3.0), (.1, -.1, 4.4), (.05, 0, H)]; trunk(k, T, [.46, .36, .30, .22, .08], '#5a3d28', '#7d5a3c', 6, 1.15); bl = []
    for i in range(8):
        a = i * TAU / 8 + rng.normal() * .2; z = 3.3 + 2.1 * (i % 3) / 2 + rng.rand() * .4; R_ = 1.9 + .5 * rng.rand(); e = A(C_(a) * R_, S_(a) * R_, z + .7); limb_(k, (0, 0, z - .9), e, .15, '#5a3d28', '#7d5a3c'); bl.append((e, 1.15 + .35 * rng.rand()))
    bl += [((0, 0, H + .3), 1.7), ((.5, .5, H - .9), 1.6), ((-.6, -.4, H - .7), 1.6)]; k.cards(bl, 24, 1.15, (0, 0, 4.4)); emit(f'oak_{"ab"[v]}', k)
for v in range(2):  # tall red-barked river tree (tiered crowns)
    k = K(); rng.seed(40 + v); H = 11.5 + 2 * v; T = [(0, 0, -.3), (.1, 0, 3), (-.1, .15, 6.5), (.1, 0, H)]; trunk(k, T, [.42, .30, .22, .05], '#61402f', '#8a6046', 5, 1.1); bl = [((0, 0, H + .1), 1.25)]
    for i in range(11):
        z = 3.6 + (H - 4.2) * i / 10; a = i * 2.4 + v; R_ = keys(i / 10, (0, 1.5), (.35, 2.1), (1, .7)); e = A(C_(a) * R_, S_(a) * R_, z + .5); limb_(k, (0, 0, z - .5), e, .11, '#61402f', '#8a6046'); bl.append((e, (1.25 - .04 * i, 1.25 - .04 * i, .82)))
    k.cards(bl, 26, 1.05, (0, 0, H * .62)); emit(f'tall_{"ab"[v]}', k)
k = K(); rng.seed(60); H = 6.6; k.horn([(0, 0, -.2), (.15, 0, 2.2), (.0, .15, 4.4), (.12, .1, H)], [.17, .13, .10, .03], 'x', '#efe6d6', '#d8c9b4', sides=10, n=40, rough=.7)
for i in range(26):
    z = .3 + 5.4 * rng.rand(); a = rng.rand() * TAU; q = .165 - .016 * z; k.box((C_(a) * q + .05 * z * .4, S_(a) * q, z), (.05, .05, .018 + .02 * rng.rand()), '#3a2f33', bev=.01)
bl = []
for i in range(7):
    a = i * 2.4; z = 3.6 + .45 * i; e = A(C_(a) * 1.0, S_(a) * 1.0, z + .4); limb_(k, (.06, .05, z - .4), e, .05, '#efe6d6', '#c9b8a2'); bl.append((e, (.95, .95, .55)))
k.cards(bl + [((.1, .1, H), (1, 1, .7))], 30, .85, (0, 0, 5)); emit('birch', k)
for v in range(3):  # giant mushrooms
    k = K(); rng.seed(70 + v); H = (4.6, 6.6, 2.4)[v]; R_ = (2.6, 3.4, 1.3)[v]; b = .5 * R_ / 2.6; t = A(.5 - .5 * v, .3, H); k.horn([(0, 0, -.3), (.05, 0, H * .3), t * A(.8, .8, .7), t + A(0, 0, .15)], [b * 1.05, b * .62, b * .6, b * 1.5], 'x', '#6f7d34', '#c3c760', sides=16, n=26, rings=9, ringdepth=.05)
    for i in range(5):
        a = i * TAU / 5; k.horn([A(C_(a), S_(a), 0) * b * .3 + A(0, 0, H * .3), A(C_(a), S_(a), 0) * b * 1.0 + A(0, 0, .3), A(C_(a), S_(a), 0) * b * 2.2 - A(0, 0, .15)], [b * .25, b * .4, .03], 'x', '#6f7d34', '#8c9a42', sides=8, n=10)
    k.disc(t, [(.01, .62 * b * 2), (R_ * .25, .60 * b * 2), (R_ * .55, .50 * b * 2), (R_ * .82, .36 * b * 2), (R_ * .97, .30 * b * 2), (R_, .20 * b * 2), (R_ * .96, .10 * b * 2), (R_ * .7, .06), (R_ * .35, -.10), (b, -.35)], '#d8d44e', '#a8b23c', 40, .13, seed=v); 
    for i in range(34):  # gills
        a = i * TAU / 34; d = A(C_(a), S_(a), 0); k.beam(t + d * b * 1.1 + A(0, 0, -.22), t + d * R_ * .86 + A(0, 0, .10), .03, .16, '#e9e3a0', bev=.005)
    emit(f'mushtree_{"abc"[v]}', k)
for nm, sz, c in (('bush', 1.0, 0), ('bush_low', .6, .1)):
    k = K(); rng.seed(int(sz * 90)); k.cards([((C_(i * 2.1) * .5 * sz, S_(i * 2.1) * .5 * sz, .42 * sz + .12 * (i % 2)), (.62 * sz, .62 * sz, .55 * sz)) for i in range(4)], 95, .55 * sz + .1, (0, 0, .1), c); emit(nm, k)

# ── ground plants ──
k = K(); rng.seed(1); V, F, C = [], [], []
for i in range(9):
    a = i * 2.4; r = .02 + .055 * math.sqrt(i); b = A(C_(a) * r, S_(a) * r, -.03); h = .30 + .22 * rng.rand(); ln = A(C_(a + rng.normal() * .5), S_(a + rng.normal() * .5), 0) * h * .42; s_ = unit(np.cross(ln, A(0, 0, 1))) * .021
    for j, (t, w) in enumerate(((0, 1), (.4, .85), (.75, .5), (1, .0))):
        p = b + A(0, 0, h * t) + ln * t * t; V += [p - s_ * w, p + s_ * w]; C += [A(1, 1, 1) * (.38 + .62 * t)] * 2
    n = len(V) - 8; F += [[n, n + 1, n + 3, n + 2], [n + 2, n + 3, n + 5, n + 4], [n + 4, n + 5, n + 7, n + 6]]
k.add(V, F, np.array(C), 'x', 0, .8); emit('grass', k, False)


def flower(k, c, h, r, col, tip, petals, heart, bend=.12, layers=1, cup=.5, leafy=True):
    c = A(c); a0 = rng.rand() * TAU; t = c + A(C_(a0) * bend, S_(a0) * bend, h); k.horn([c - A(0, 0, .03), (c + t) / 2 + A(C_(a0), S_(a0), 0) * -.02, t], [.009, .007, .006], 'x', '#3f6a26', '#6f9a3a', sides=5, n=6); up = unit(t - c + A(0, 0, .5))
    for l in range(layers):
        for i in range(petals):
            a = TAU * (i + .5 * l) / petals; d = A(C_(a), S_(a), 0); k.plate(t, d + up * (cup + .3 * l), up, r * (1 - .2 * l), r * 5.2 / petals, 'x', col, tip, thick=.06, curl=.10, point=.2, wmax=.62, nu=6, nv=4, rough=.6)
    k.rock(t + up * r * .10, r * .22, 'x', heart, 1, 6, 2)
    if leafy:
        for i in range(2):
            a = a0 + PI * i + 1; k.plate(c + A(0, 0, h * .12), (C_(a), S_(a), .7), (0, 0, 1), h * .5, h * .14, 'x', '#3f6f26', '#7fae3c', thick=.08, curl=-.2, point=1, nu=6, nv=4)


k = K(); rng.seed(2); [flower(k, (rng.normal() * .16, rng.normal() * .16, 0), .22 + .12 * rng.rand(), .085, '#f3efe2', '#ffffff', 9, '#f0b52c', cup=.12) for _ in range(5)]; emit('daisy', k, False)
k = K(); rng.seed(3); [flower(k, (rng.normal() * .22, rng.normal() * .22, 0), .55 + .35 * rng.rand(), .20, '#e0701a', '#ffb43a', 5, '#7a3a10', cup=.75, bend=.15, layers=2) for _ in range(3)]; emit('poppy', k, False)
k = K(); rng.seed(4); [flower(k, (rng.normal() * .14, rng.normal() * .14, 0), .24 + .14 * rng.rand(), .07, '#4c6fe0', '#a8c4ff', 5, '#fff3b0', cup=.3) for _ in range(7)]; emit('bluebell', k, False)
k = K(); rng.seed(5)
for i in range(15):  # pink plume reeds
    c = A(rng.normal() * .2, rng.normal() * .2, 0); h = .6 + .45 * rng.rand(); ln = A(rng.normal() * .1, rng.normal() * .1, 0); k.horn([c - A(0, 0, .04), c + ln * .4 + A(0, 0, h * .45), c + ln * .8 + A(0, 0, h * .62), c + ln * 1.1 + A(0, 0, h * .85), c + ln * 1.4 + A(0, 0, h)], [.010, .009, .038, .034, .012], 'x', '#7a3a4a', '#ff9fb0', sides=7, n=14, rings=7, ringdepth=.2, rough=.8)
emit('plume', k, False)
k = K(); rng.seed(6)
for i in range(9):  # fern
    a = i * 2.4; d = A(C_(a), S_(a), 0); L = .55 + .2 * rng.rand(); P = spline([(0, 0, 0), d * L * .4 + A(0, 0, L * .55), d * L * .85 + A(0, 0, L * .55), d * L * 1.15 + A(0, 0, L * .25)], 10); T = unit(np.gradient(P, axis=0)); s_ = unit(np.cross(d, A(0, 0, 1)))
    for j in range(1, 10):
        for m in (1, -1):
            k.plate(P[j], s_ * m + T[j] * .7, np.cross(T[j], s_) * (1 if np.cross(T[j], s_)[2] > 0 else -1), .20 * (1 - j / 11), .062 * (1 - j / 16), 'x', '#2c6a2a', '#8fc24a', thick=.05, curl=-.15, point=1, nu=4, nv=3, rough=.6)
emit('fern', k, False)
k = K(); rng.seed(8)
for i in range(7):  # big jungle leaves
    a = i * 2.4; d = A(C_(a), S_(a), 0); h = .35 + .3 * rng.rand(); e = d * .3 + A(0, 0, h); k.horn([(0, 0, -.03), e * .6 + A(0, 0, .08), e], [.018, .014, .010], 'x', '#4f8a2c', '#8fc24a', sides=6, n=8); k.plate(e - d * .05, d + A(0, 0, .15), (0, 0, 1), .42 + .15 * rng.rand(), .32, 'x', '#2f7a2c', '#a6d648', edge='#d2ec78', thick=.07, curl=-.32, point=.75, wmax=.32, nu=9, nv=7, rough=.4)
emit('bigleaf', k, False)
k = K(); rng.seed(9)
for i in range(6):  # red mushrooms
    c = A(rng.normal() * .16, rng.normal() * .16, 0); h = .10 + .14 * rng.rand(); r = h * .55; k.horn([c - A(0, 0, .03), c + A(0, 0, h)], [r * .28, r * .2], 'x', '#efe2c4', '#fff4dc', sides=8, n=5); k.disc(c + A(0, 0, h - .01), [(.002, r * .8), (r * .5, r * .66), (r * .85, r * .36), (r, 0), (r * .8, -.01), (r * .2, .01)], '#d8472c', '#a82a20', 18, .05, '#fff0d8', i)
emit('shroom', k, False)
k = K(); rng.seed(10)
for i in range(5):  # glowcaps
    c = A(rng.normal() * .22, rng.normal() * .22, 0); h = .22 + .35 * rng.rand(); r = .10 + .06 * rng.rand(); e = c + A(rng.normal() * .06, rng.normal() * .06, h); k.horn([c - A(0, 0, .03), (c + e) / 2 + U3() * .02, e], [.018, .013, .012], 'x', '#8fb8c0', '#d8fff8', sides=7, n=7, emit=.15); k.disc(e, [(.002, r * 1.0), (r * .45, r * .85), (r * .8, r * .45), (r, 0), (r * .8, -.005), (r * .2, .01)], '#2ad8c8', '#8affef', 18, .06, seed=i, emit=.7)
emit('glowcap', k, False)
k = K(); rng.seed(11)
for i in range(4):
    c = A(rng.normal() * .5, rng.normal() * .5, .02); r = .22 + .16 * rng.rand(); k.disc(c, [(.002, .0), (r * .5, .004), (r * .92, .008), (r, .035), (r * .98, .0)], '#4f9a3c', '#8fc24a', 22, .08, seed=i)
flower(k, (.1, .1, .0), .06, .16, '#f08ab8', '#fff0f6', 8, '#ffd23a', 0, 2, .7, False); emit('lilypad', k, False)

# ── rocks ──
for i, (nm, r, f) in enumerate((('rock_a', (1.0, .85, .7), 15), ('rock_b', (1.3, .8, .55), 12), ('rock_c', (.7, .75, 1.15), 17), ('cliff_a', (3.4, 2.3, 5.2), 22), ('cliff_b', (4.6, 2.6, 3.6), 24), ('spire', (1.7, 1.5, 7.0), 18))):
    k = K(); k.rock((0, 0, r[2] * .45), r, 'x', '#8b8894' if i < 3 else '#858496', 100 + i * 3, f, 5 if i < 3 else 6, moss='#6f9a3a', sharp=60, hi=.45)
    if i >= 3:  # stacked satellites break up the silhouette
        rng.seed(i)
        for j in range(7):
            a = j * TAU / 7 + rng.rand(); q = rng.uniform(.35, .6); k.rock((C_(a) * r[0] * .78, S_(a) * r[1] * .85, r[2] * rng.uniform(.02, .75)), A(r) * A(q, q, q * rng.uniform(.5, 1.0)), 'x', '#7d7c8e', 200 + i * 9 + j, 13, 4, moss='#6f9a3a', sharp=44, hi=.45)
    emit(nm, k)
for nm, n, c0, c1, s_ in (('crystal_a', 9, '#1466b8', '#86f2ff', 1.5), ('crystal_b', 7, '#8a2a9a', '#ffa8f4', 1.0)):
    k = K(); rng.seed(n); k.rock((0, 0, .05), (.7 * s_, .6 * s_, .28 * s_), 'x', '#6d6a80', n, 13, 4)
    for i in range(n):
        a = i * 2.4; q = .12 * math.sqrt(i) * s_; h = s_ * (1.25 - .09 * i) * rng.uniform(.8, 1.1); k.crystal((C_(a) * q, S_(a) * q, .1), (C_(a) * .16 * i ** .6, S_(a) * .16 * i ** .6, 1), h, h * .16, 'x', c0, c1, emit=.5, seed=i)
    emit(nm, k)

# ── structures ──
W1, W2, ST, PL, THATCH, THT = '#6b4a30', '#4d3524', '#9a94a0', '#efe0c2', '#5f8a34', '#a9c654'
k = K(); rng.seed(30)  # cottage: 5 x 4 m, moss-shingled, crooked chimney
for i in range(26):
    a = TAU * i / 26; x, y = 2.75 * np.sign(C_(a)) * abs(C_(a)) ** .35, 2.25 * np.sign(S_(a)) * abs(S_(a)) ** .35; k.rock((x, y, .16), (.42, .34, .32), 'x', ST, i, 12, 3)
k.box((0, 0, 1.55), (2.45, 1.95, 1.35), PL, bev=.06, tint=.02)
for x in (-2.45, -.85, .85, 2.45):
    for y in (-1.95, 1.95):
        k.beam((x, y, .2), (x * 1.01, y * 1.01, 2.95), .20, .20, W1)
for z in (.38, 1.75, 2.90):
    for y in (-1.98, 1.98):
        k.beam((-2.6, y, z), (2.6, y, z + .03), .17, .17, W2)
    for x in (-2.48, 2.48):
        k.beam((x, -2.1, z), (x, 2.1, z - .02), .17, .17, W2)
for x, s_ in ((-1.65, 1), (1.65, -1)):
    k.beam((x - .7 * s_, -2.0, .45), (x + .7 * s_, -2.0, 1.7), .12, .10, W1)
for x in (-2.35, 2.35):  # gables
    k.add([(x, -2.0, 2.9), (x, 2.0, 2.9), (x, 0, 4.75)], [[0, 1, 2]], lin(PL), 'x', 0, .8, True); k.beam((x * 1.02, 0, 2.9), (x * 1.02, 0, 4.7), .16, .16, W1); k.beam((x * 1.02, -1.2, 2.95), (x * 1.02, 0, 4.0), .13, .13, W1); k.beam((x * 1.02, 1.2, 2.95), (x * 1.02, 0, 4.0), .13, .13, W1)
for sgn in (1, -1):  # shingles
    for r_ in range(9):
        f = r_ / 8; y = 2.62 * (1 - f); z = 2.62 + 2.25 * f + .14 * S_(f * PI) * -1
        for c_ in range(17):
            x = -3.05 + .375 * c_ + .18 * (r_ % 2) + rng.normal() * .03; k.plate((x, sgn * (y - .28), z + .24), (rng.normal() * .06, sgn * .76, -.65), (0, sgn * .65, .76), .62, .44, 'x', '#44702a' if rng.rand() < .7 else '#7a5a34', THT if rng.rand() < .7 else '#c49a5a', thick=.16, curl=.04, point=.12, wmax=.5, nu=5, nv=4, rough=.9)
    k.beam((-3.15, sgn * 2.62, 2.62), (-3.15, 0, 4.95), .14, .18, W1); k.beam((3.15, sgn * 2.62, 2.62), (3.15, 0, 4.95), .14, .18, W1)
k.beam((-3.3, 0, 4.98), (3.3, 0, 5.0), .24, .22, W2)
for i in range(10):
    k.rock((1.5 + .03 * S_(i), .95, 3.2 + .27 * i), (.38 - .008 * i, .36 - .008 * i, .19), 'x', ST, 50 + i, 11, 3)
k.box((0, -2.03, 1.22), (.52, .06, .98), '#3f7a6a', bev=.03); [k.box((x, -2.10, 1.22), (.022, .02, .95), '#2c564c') for x in (-.26, 0, .26)]; k.beam((-.62, -2.06, .2), (-.62, -2.06, 2.3), .16, .16, W2); k.beam((.62, -2.06, .2), (.62, -2.06, 2.3), .16, .16, W2); k.beam((-.8, -2.08, 2.32), (.8, -2.08, 2.32), .22, .2, W2); k.rock((.36, -2.13, 1.15), .05, 'x', '#e8c060', 1, 8, 2); k.box((0, -2.45, .10), (.8, .38, .12), ST, bev=.05)
for x, y, rz in ((-1.68, -2.0, 0), (1.68, -2.0, 0), (-2.5, 0, 90), (2.5, 0, 90)):
    R_ = lambda a, b: (x + a * C_(math.radians(rz)) + b * S_(math.radians(rz)) * np.sign(-x), y + a * S_(math.radians(rz)) - b * C_(math.radians(rz)), 0); c = A(R_(0, .03)); k.box(c + A(0, 0, 1.72), (.42, .05, .42), '#ffcf70', (0, 0, rz), .02, 0, .9)
    for a, b, w, h in ((-.44, 0, .05, .50), (.44, 0, .05, .50), (0, 0, .03, .44), (0, .46, .52, .05), (0, -.46, .56, .06), (0, 0, .44, .03)):
        k.box(A(R_(a, .08)) + A(0, 0, 1.72 + b), (w, .05, h), W2, (0, 0, rz))
    k.box(A(R_(0, .24)) + A(0, 0, 1.12), (.55, .15, .11), W1, (0, 0, rz))
    for i in range(9):
        p = A(R_(-.45 + .11 * i, .24 + .05 * (i % 2))) + A(0, 0, 1.24); k.plate(p, U3() * .4 + A(0, 0, 1), U3(), .2, .1, 'x', '#3f7a2a', '#a2cf45', thick=.1, nu=4, nv=3); k.rock(p + A(0, 0, .12 + .05 * rng.rand()), .055, 'x', ('#e0584a', '#ffc23c', '#f4efff')[i % 3], i, 7, 2)
emit('cottage', k)
k = K(); rng.seed(31)  # lantern post
k.beam((0, 0, -.2), (.03, 0, 2.5), .13, .13, W1); k.beam((-.05, 0, 2.36), (.68, 0, 2.52), .09, .1, W2); k.beam((.05, 0, 1.95), (.42, 0, 2.42), .06, .07, W2); [k.rock((C_(i * 1.3) * .16, S_(i * 1.3) * .16, .05), (.14, .12, .12), 'x', ST, i, 11, 3) for i in range(5)]
k.horn([(.58, 0, 2.48), (.58, 0, 2.32)], [.012, .012], 'x', '#3a3034', '#3a3034', sides=6, n=4); k.disc((.58, 0, 2.12), [(.01, .22), (.05, .18), (.16, .08), (.17, .05), (.02, .05)], '#4a3a40', '#6a5248', 8); k.disc((.58, 0, 1.92), [(.09, .24), (.115, .12), (.09, 0), (.01, -.01)], '#ffe08a', '#ffc04a', 10, emit=1); k.disc((.58, 0, 1.86), [(.01, .07), (.13, .06), (.13, .01), (.03, -.05)], '#6a5248', '#4a3a40', 8)
for i in range(4):
    a = i * PI / 2 + .4; k.beam((.58 + C_(a) * .125, S_(a) * .125, 1.88), (.58 + C_(a) * .125, S_(a) * .125, 2.18), .02, .02, '#4a3a40', bev=.004)
emit('lantern', k)
k = K(); rng.seed(32)  # waystone
for i, (r_, z, h) in enumerate(((1.75, .06, .16), (1.35, .30, .14))):
    for j in range(12 - 2 * i):
        a = TAU * j / (12 - 2 * i); k.box((C_(a) * r_ * .76, S_(a) * r_ * .76, z), (r_ * .27, r_ * .215, h), ST, (rng.normal() * 2, rng.normal() * 2, math.degrees(a)), .05)
    k.disc((0, 0, z + h * .6), [(.01, 0), (r_ * .8, 0)], '#8a8494', '#8a8494', 20)
k.rock((0, 0, 1.75), (.52, .36, 1.75), 'x', '#77738a', 8, 15, 5, moss='#6f9a3a', sharp=60)
for i in range(7):  # spiral of light
    pass
sp = [(.30 * (1 - t) * C_(t * 9), -.40 - .0 * t, 1.9 + .42 * (1 - t) * S_(t * 9)) for t in np.linspace(0, 1, 26)]; k.horn(sp, [.030] * 26, 'x', '#48e8d8', '#c8fff4', sides=6, n=60, emit=1, tip_emit=1); [k.crystal((C_(a) * 1.25, S_(a) * 1.25, .35), (C_(a) * .25, S_(a) * .25, 1), .55, .10, 'x', '#1a9a9a', '#a0fff0', emit=.6, seed=i) for i, a in enumerate(np.linspace(0, TAU, 5, endpoint=False) + .6)]; emit('waystone', k)


def column(k, x, y, h, r, broken=False, seed=0):
    k.box((x, y, .14), (r * 1.55, r * 1.55, .20), ST, bev=.06); n = int(h / .62)
    for i in range(n):
        k.disc((x + rng.normal() * .02, y + rng.normal() * .02, .32 + .62 * i), [(.01, .62), (r * .93, .62), (r, .57), (r * .985, .3), (r, .04), (r * .93, 0)], '#aaa4ae', '#8f8a98', 16, .03, seed=seed + i)
    if broken:
        k.rock((x, y, .32 + .62 * n), (r * .9, r * .9, .35), 'x', ST, seed, 10, 3)
    else:
        k.box((x, y, .42 + .62 * n), (r * 1.4, r * 1.4, .14), ST, bev=.05)
    for i in range(5):
        a = rng.rand() * TAU; k.plate((x + C_(a) * r, y + S_(a) * r, .32 + rng.rand() * h * .8), (0, 0, -1), (C_(a), S_(a), 0), .8 * rng.rand() + .3, .35, 'x', '#3f6f26', '#7fae3c', thick=.12, point=.7, rough=.9)


k = K(); rng.seed(33); column(k, 0, 0, 3.8, .42, False, 3); emit('pillar', k); k = K(); column(k, 0, 0, 2.0, .42, True, 9); k.rock((1.0, .5, .2), (.5, .42, .34), 'x', ST, 4, 12, 4, moss='#6f9a3a'); emit('pillar_broken', k)
k = K(); rng.seed(34); column(k, -2.4, 0, 4.3, .5, False, 1); column(k, 2.4, 0, 4.3, .5, False, 5)  # moon arch
for i in range(13):
    a = PI * i / 12; k.box((C_(a) * 2.4, 0, 4.75 + S_(a) * 2.0), (.36, .48, .30), ST if i % 2 else '#a8a0b0', (0, -math.degrees(a) + 90 + rng.normal() * 2, 0), .06)
k.disc((0, -.50, 6.75), [(.01, .06), (.30, .05), (.36, 0)], '#7df0e0', '#2ab0a8', 20, n=(0, -1, 0), emit=.9)
for i in range(16):
    x = rng.uniform(-2.6, 2.6); z = 4.75 + math.sqrt(max(1 - (x / 2.7) ** 2, 0)) * 1.9; k.horn([(x, -.4, z), (x + rng.normal() * .1, -.52, z - .6), (x + rng.normal() * .15, -.48, z - .7 - rng.rand())], [.03, .025, .008], 'x', '#3f6f26', '#7fae3c', sides=5, n=8)
emit('arch', k)
k = K(); rng.seed(35)  # bridge, 9 m along Y
for i in range(25):
    y = -4.5 + .375 * i; z = .75 * C_(y / 4.5 * PI / 2); k.box((rng.normal() * .04, y, z), (1.15, .165, .055), W1 if i % 3 else '#8c5a3a', (-math.degrees(math.atan(.75 * PI / 9 * S_(y / 4.5 * PI / 2))), 0, rng.normal() * 1.2), .02)
for x in (-1.08, 1.08):
    P = [(x, y, .75 * C_(y / 4.5 * PI / 2)) for y in np.linspace(-4.6, 4.6, 9)]
    for a, b in zip(P, P[1:]):
        k.beam(A(a) - A(0, 0, .14), A(b) - A(0, 0, .14), .16, .2, W2); k.beam(A(a) + A(0, 0, .92), A(b) + A(0, 0, .92), .10, .10, W1)
    [k.beam(A(p) - A(0, 0, .3 if abs(p[1]) < 4 else .8), A(p) + A(0, 0, 1.02), .13, .13, W2) for p in P]
emit('bridge', k)
k = K(); rng.seed(36); [k.beam((x, 0, -.3), (x + .02, .02, 1.02), .13, .13, W1) for x in (-1.2, 0, 1.2)]; k.beam((-1.35, -.09, .78), (1.35, -.08, .84), .06, .13, '#8c5a3a'); k.beam((-1.35, -.09, .44), (1.35, -.08, .40), .06, .13, W1); emit('fence', k)
k = K(); rng.seed(37); k.beam((0, 0, -.3), (.03, 0, 1.9), .14, .14, W1); k.box((.28, -.10, 1.62), (.52, .035, .15), '#a9794c', (0, -4, 0)); k.box((-.22, -.10, 1.24), (.46, .035, .14), '#a9794c', (0, 5, 0)); [k.box((.02 + .13 * i, -.145, 1.62 + .01 * i), (.045, .01, .035), W2) for i in range(5)]; [k.box((-.46 + .12 * i, -.145, 1.24), (.04, .01, .03), W2) for i in range(4)]; emit('sign', k)
k = K(); rng.seed(38); k.box((0, 0, .36), (.36, .36, .36), '#a9794c'); [k.box((sx * .34, sy * .34, .36), (.06, .06, .38), W1) for sx in (-1, 1) for sy in (-1, 1)]; [k.box((0, sy * .36, z), (.38, .03, .06), W1) for sy in (-1, 1) for z in (.06, .66)]; [k.box((sx * .36, 0, z), (.03, .38, .06), W1) for sx in (-1, 1) for z in (.06, .66)]
k.disc((.95, .1, 0), [(.01, .82), (.24, .82), (.27, .84), (.33, .6), (.35, .42), (.33, .22), (.27, 0), (.01, 0)], '#8c5a3a', '#7a4a2c', 14); [k.disc((.95, .1, z), [(r_ - .02, .07), (r_ + .015, .07), (r_ + .015, 0), (r_ - .02, 0)], '#4a4450', '#6a6470', 14) for z, r_ in ((.14, .315), (.60, .33))]; emit('crates', k)
k = K(); rng.seed(39); k.horn([(-1.9, 0, .30), (-.6, .06, .34), (.7, -.05, .32), (1.9, .05, .30)], [.38, .34, .33, .30], 'x', '#6b4a32', '#7d5a3c', sides=14, n=24, rings=3, ringdepth=.06, rough=.95); k.disc((1.9, .05, .30), [(.01, .02), (.12, .022), (.20, .02), (.29, 0)], '#d8b07a', '#a9794c', 14, n=(1, 0, 0)); k.horn([(-.5, .1, .5), (-.6, .3, .95), (-.7, .35, 1.15)], [.10, .07, .03], 'x', '#6b4a32', '#7d5a3c', sides=7, n=8)
for i in range(26):
    p = A(rng.uniform(-1.7, 1.7), rng.normal() * .13, .62); k.plate(p, A(rng.normal(), rng.normal(), .1), (0, 0, 1), .28, .24, 'x', '#44702a', '#93b545', thick=.25, point=.3, nu=5, nv=4, rough=.9)
emit('log', k)
k = K(); rng.seed(40); k.box((0, 0, .26), (.46, .30, .24), W1); k.disc((-.47, 0, .50), [(.01, 0), (.30, 0)], W2, W2, 16, n=(-1, 0, 0)); a_ = np.linspace(0, PI, 9)  # chest
for a, b in zip(a_, a_[1:]):
    m = (a + b) / 2; k.box((0, C_(m) * .27, .50 + S_(m) * .22), (.47, .06, .035), '#8c5a3a', (90 - math.degrees(m) if False else math.degrees(m) - 90, 0, 0), .012)
for x in (-.40, .40):
    k.box((x, 0, .26), (.04, .315, .255), '#e0b04a', bev=.012); [k.box((x, C_(m) * .29, .50 + S_(m) * .245), (.04, .066, .025), '#e0b04a', (math.degrees(m) - 90, 0, 0), .008) for m in (a_[:-1] + a_[1:]) / 2]
k.box((0, -.32, .47), (.08, .03, .10), '#e0b04a', bev=.015); k.rock((0, -.36, .47), .035, 'x', '#5ae8d8', 1, 8, 2); emit('chest', k)
k = K(); rng.seed(41)  # campfire
[k.rock((C_(i * TAU / 9) * .52, S_(i * TAU / 9) * .52, .06), (.17, .15, .14), 'x', ST, i, 12, 3) for i in range(9)]; [k.beam((C_(a) * .38, S_(a) * .38, .06), (-C_(a) * .06, -S_(a) * .06, .42), .10, .10, '#3a2620') for a in (0, 1.3, 2.5, 3.8, 5)]; k.rock((0, 0, .07), (.28, .28, .07), 'x', '#ff7a2a', 3, 10, 3); emit('campfire', k)
k = K(); rng.seed(42)  # tent
for sg_ in (1, -1):
    V = [(x, sg_ * 1.3 * (1 - t) + sg_ * .06, 1.75 * t - .10 * S_(t * PI) - .05 * S_((x + 1.4) / 2.8 * PI) * t) for x in np.linspace(-1.4, 1.4, 9) for t in np.linspace(0, 1, 7)]; C = [lin('#d8c49a' if (i // 7) % 4 else '#c8623a') * (.8 + .2 * (i % 7) / 6) for i in range(63)]; k.add(V, [[i * 7 + j, i * 7 + j + 1, i * 7 + j + 8, i * 7 + j + 7] for i in range(8) for j in range(6)], np.array(C), 'x', 0, .9)
[k.beam((x, y * 1.35, -.1), (x, -y * .12, 1.95), .07, .07, W1) for x in (-1.42, 1.42) for y in (-1, 1)]; k.beam((-1.6, 0, 1.76), (1.6, 0, 1.76), .07, .07, W2); k.box((0, 0, .06), (1.2, .5, .06), '#3f7a6a', bev=.05); emit('tent', k)
k = K(); rng.seed(43)  # capture charm: a caged songstone
k.rock((0, 0, 0), .075, 'x', '#ffd27a', 5, 14, 3, hi=.9); k.U[-1][:, 0] = .75
for i in range(3):
    a = PI * i / 3; k.horn([(C_(a) * .11 * C_(t), S_(a) * .11 * C_(t), .11 * S_(t)) for t in np.linspace(0, TAU, 13)], [.0095] * 13, 'x', '#7a4a2c', '#c98a4c', sides=6, n=36)
k.disc((0, 0, .10), [(.002, .035), (.030, .025), (.034, 0), (.02, -.01)], '#e0b04a', '#c08a30', 12); emit('charm', k)
k = K(); rng.seed(44)  # healing herb
for i in range(9):
    a = i * 2.4; k.plate((0, 0, .02), (C_(a), S_(a), 1.1), (-C_(a), -S_(a), 1), .34, .11, 'x', '#1f7a5a', '#7af0b0', edge='#d8ffe8', edge_emit=.35, thick=.08, curl=-.15, point=.9)
[k.rock((C_(i * 2.1) * .06, S_(i * 2.1) * .06, .30 + .03 * i), .035, 'x', '#ff8ac0', i, 8, 2) for i in range(4)]; emit('herb', k)
k = K(); rng.seed(45); k.cards([((0, 0, .45), (.55, .55, .45)), ((.3, .2, .35), .4)], 120, .5, (0, 0, .1))
for i in range(22):
    d = U3(); d[2] = abs(d[2]) * .9; k.rock(A(0, 0, .45) + d * A(.62, .62, .5), .062, 'x', '#e83a6a', i, 9, 2, hi=.9)
emit('berrybush', k)
k = K(); rng.seed(46)  # ancient guardian statue half: a stone cragmaw head for the ruins
k.rock((0, 0, 1.1), (1.5, 1.3, 1.25), 'x', ST, 9, 16, 5, moss='#6f9a3a', sharp=60); k.rock((0, -.95, 1.75), (.95, .45, .32), 'x', '#a8a0b0', 10, 12, 4, moss='#6f9a3a'); k.rock((0, -1.1, .55), (.8, .45, .38), 'x', '#a8a0b0', 12, 12, 4)
for m in (1, -1):
    k.rock((m * .45, -1.22, 1.40), .13, 'x', '#48e8d8', 3, 10, 3); k.U[-1][:, 0] = .9; k.horn([(m * .7, -1.1, .7), (m * 1.05, -1.6, .9), (m * 1.1, -1.75, 1.5), (m * .95, -1.6, 1.95)], [.2, .18, .11, .02], 'x', '#b8b0b8', '#d8d0d0', sides=10, n=14, rings=5)
emit('guardian', k)

sc = bpy.context.scene; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLEND, 'env.blend'), compress=True)
x = y = row = 0
for n, obs in made:  # contact sheet
    d = max(max(o.dimensions[0], o.dimensions[1], o.dimensions[2] * .4) for o in obs); f = 3.2 / max(max(o.dimensions) for o in obs)
    for o in obs:
        o.hide_set(False); o.hide_render = False; o.scale = (f,) * 3; o.location = (x * 4.0, -y * 4.6, 0)
    x += 1
    if x == 9:
        x = 0; y += 1
studio((16, -11, 0), 17, (1800, 1150), 0, 38); sc.cycles.samples = 12; sc.render.filepath = os.path.join(PREVIEW, 'env.png'); bpy.ops.render.render(write_still=True)
