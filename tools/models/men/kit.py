# What all our soldiers are made with (docs/men.md): surfaces, weights, paint, the picture with its baked shade, and the file. Runs in Blender, which traces the shade and takes the pictures; all else is numpy.
#
# Every part is a NET, rows by columns of points. The net itself is the mesh of the game. A smooth surface through the same points, sampled once for each point of the picture, carries folds, seams and paint. So mesh and picture fit by
# construction and nothing is projected.
import importlib.util, json, math, os, struct, sys, zlib
import numpy as np

np.seterr(all='ignore')
BLENDER = importlib.util.find_spec('bpy') is not None
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.append(os.path.dirname(HERE))
from smaller import QUALITY
V = lambda *a: np.array(a, float)
unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))       # soft step from 0 at a to 1 at b
band = lambda a, b, x, s=.02: step(a - s, a + s, x) * (1 - step(b - s, b + s, x))              # 1 between a and b, soft edges
mix = lambda a, b, t: a + (b - a) * (t[..., None] if np.ndim(t) else t)
move = lambda M, P: P @ M[:3, :3].T + M[:3, 3]
inv = np.linalg.inv
rgb = lambda r, g, b: V(r, g, b) / 255

# ---------------------------------------------------------------- the skeleton
BONES = json.load(open(os.path.join(HERE, 'skeleton.json')))['bones']
NAMES = [b['name'] for b in BONES]
PARENT = {b['name']: b['parent'] for b in BONES}
def turn_of(q): x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def place(p, R=None): M = np.eye(4); M[:3, 3] = p; M[:3, :3] = np.eye(3) if R is None else R; return M
def about(axis, degrees):
    """A turn by so many degrees about an axis: 'x', 'y', 'z' or a vector."""
    x, y, z = unit(V(*{'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}.get(axis, axis))) if isinstance(axis, str) else unit(np.asarray(axis, float)); a = math.radians(degrees); s = math.sin(a / 2); return turn_of((x * s, y * s, z * s, math.cos(a / 2)))
REST = {b['name']: place(b['place'], turn_of(b.get('turn', (0, 0, 0, 1)))) for b in BONES}          # of the man that is being made: `seat` may move some of them
def seat(bone, on, p):
    """This man has the bone at p in the space of another one."""
    REST[bone] = place(move(REST[on], V(*p)[None])[0], REST[bone][:3, :3])

# ---------------------------------------------------------------- surfaces
def curve(k, P, x, loop=False, flat=1):
    """Smooth curve through the points P[0..n-1] at the knots k, read at x. flat > 1 keeps long stretches straight and rounds only the short ones (boxes)."""
    if loop: k = np.r_[k[-2:] - 1, k, k[:2] + 1]; P = np.concatenate([P[-2:], P, P[:2]])
    h = np.diff(k); s = (slice(None),) + (None,) * (P.ndim - 1); d = (P[1:] - P[:-1]) / h[s]; w = h ** flat; m = np.empty_like(P)
    m[1:-1] = (d[:-1] * w[:-1][s] + d[1:] * w[1:][s]) / (w[:-1] + w[1:])[s]; m[0] = d[0]; m[-1] = d[-1]
    i = np.clip(np.searchsorted(k, x, 'right') - 1, 0, len(k) - 2); t = ((x - k[i]) / h[i])[s]; H = h[i][s]
    return (1 + 2 * t) * (1 - t) ** 2 * P[i] + t * (1 - t) ** 2 * H * m[i] + t * t * (3 - 2 * t) * P[i + 1] + t * t * (t - 1) * H * m[i + 1]

def knots(P, loop):
    Q = np.concatenate([P, P[:1]]) if loop else P
    L = np.maximum(np.linalg.norm(np.diff(Q, axis=0), axis=-1).mean(1), 1e-4); L = np.maximum(L, L.sum() * .004)
    k = np.r_[0, np.cumsum(L)]; return (k / k[-1])[:len(P)], L.sum()

def normals(G, loop):
    """Unit normals of a grid of points; ends where the grid closes to a point take their neighbours'."""
    du = np.gradient(G, axis=0); dv = np.gradient(np.concatenate([G[:, -2:], G, G[:, :2]], 1), axis=1)[:, 2:-2] if loop else np.gradient(G, axis=1)
    n = np.cross(dv, du); a = np.linalg.norm(n, axis=-1); ok = np.median(a, 1) > np.median(a) * .02; r = np.arange(len(G)); good = r[ok]
    return unit(n[good[np.abs(r[:, None] - good[None]).argmin(1)]] if len(good) else n)

FLIP = np.diag([1., -1, 1, 1])
AWAY = np.eye(4); AWAY[1, 3] = -9                # what he holds is painted away from the hand, so that neither throws a shade on the other
class Part:
    """net: (rows, cols, 3). loop: the columns close to a ring. space: a bone in whose own space the net lies (what he holds), or None: the man at rest. both: also on his right side, mirrored, with the same picture.
    like: another part whose piece of the picture it takes. shift, twins: pack_rects. bones: f(points) -> {bone: weight}, of the left side. paint: f(Canvas). fine: points of the picture for a length, against the others. only: shown with this choice alone, such as 'a:1' (docs/men.md)."""
    shift, twins = (0, 0), ()
    def __init__(s, name, net, bones, paint, loop=True, flat=1, space=None, both=False, fine=1., point=True, only=None, inside=None, like=None):
        s.name, s.net, s.loop, s.flat, s.bones, s.paint, s.fine, s.point, s.only, s.space, s.like = name, np.asarray(net, float), loop, flat, bones, paint, fine, point, only, space, like
        rest = REST[space] if space else np.eye(4)
        s.places = [(AWAY @ rest if space else rest, rest, '_l')] + ([(FLIP @ rest, FLIP @ rest, '_r')] if both else [])
        s.ku, s.lu = knots(s.net, False); s.kv, s.lv = knots(s.net.transpose(1, 0, 2), loop)
        u, v = np.linspace(0, 1, 40), np.linspace(0, 1, 40, endpoint=not loop); G = s.at(u, v)
        m = V(*inside) if inside is not None else G.mean(1, keepdims=True) if loop else np.concatenate([G[0], G[-1], G[:, 0], G[:, -1]]).mean(0)
        s.sign = 1. if ((G - m) * normals(G, loop)).sum() > 0 else -1.
    def at(s, u, v): return curve(s.kv, curve(s.ku, s.net, u, False, s.flat).transpose(1, 0, 2), v, s.loop, s.flat).transpose(1, 0, 2)
    def uv(s, q, moved=True):
        """Picture coordinates of (u, v) inside the part's own rectangle. moved = False: inside that of its first twin, to the last bit the same for all of them."""
        x0, y0, h, w, rot = s.rect; x0, y0 = (x0, y0) if moved else (x0 - s.shift[0], y0 - s.shift[1]); i, j = y0 + .5, x0 + .5; a, b = (q[:, 1], q[:, 0]) if rot else (q[:, 0], q[:, 1]); H, W = (w, h) if rot else (h, w)
        return np.stack([(j + b * (W - 1)) / SIZE, (i + a * (H - 1)) / SIZE], 1)
    def near(s, p):
        """Point and normal of the surface nearest to p."""
        u = np.linspace(0, 1, 120); v = np.linspace(0, 1, 120, endpoint=not s.loop); G = s.at(u, v); i, j = np.unravel_index(((G - p) ** 2).sum(-1).argmin(), G.shape[:2]); return G[i, j], normals(G, s.loop)[i, j] * s.sign

# ---------------------------------------------------------------- shapes
def ring(c, f, b, l, r, n=2., turn=None, z=None, axes=((1, 0, 0), (0, 1, 0))):
    """Closed section round c: reach to the front f, back b, left l, right r; n = 2 round, more = boxy. turn: angles in degrees (0 front, 90 left)."""
    a = np.radians(turn); C, S = np.cos(a), np.sin(a); p = lambda x: np.sign(x) * np.abs(x) ** (2 / n)
    P = V(*c) + np.outer(p(C) * np.where(C > 0, f, b), axes[0]) + np.outer(p(S) * np.where(S > 0, l, r), axes[1])
    if z is not None: P[:, 2] += z
    return P
def sides(*a): return [-180] + [-x for x in a[::-1]] + [0] + list(a)     # symmetrical columns, the seam at the back
def round_(n, start=180): return [start + i * 360 / n for i in range(n)]
def limb(rows, turn, axes): return np.array([ring(c, f, b, l, r, n, turn, None, axes) for c, f, b, l, r, n in rows])
def pipe(path, radii, cols=6, up=(0, 0, 1), close=(False, True), turn=0.):
    """A tube along a path; radii per point, one number or (across, upwards). close rounds the ends to a point."""
    P = np.array(path, float); T = unit(np.gradient(P, axis=0)); rows = []; a = np.radians(np.arange(cols) * 360 / cols + turn)
    for p, t, r in zip(P, T, radii):
        x = unit(np.cross(V(*up), t)); y = np.cross(t, x); rx, ry = (r, r) if np.ndim(r) == 0 else r; rows.append(p + np.outer(np.cos(a) * rx, x) + np.outer(np.sin(a) * ry, y))
    if close[0]: rows.insert(0, np.repeat(rows[0].mean(0, keepdims=True), cols, 0) - T[0] * np.max(radii[0]) * .35)
    if close[1]: rows.append(np.repeat(rows[-1].mean(0, keepdims=True), cols, 0) + T[-1] * np.max(radii[-1]) * .35)
    return np.array(rows)
def pillow(c, right, up, out, w, h, d, edge=.12, rows=1, cols=1, sink=.1, bulge=.0, top=1., wall=0.):
    """A bag or pad lying on something: open below, rounded edges. c: middle of its back. rows, cols: fields of its face. top: width of the upper end. wall > 0: its sides stand upright up to this part of the depth d (for packs)."""
    right, up, out = [unit(V(*a)) for a in (right, up, out)]
    def line(s, n):
        i = np.linspace(-s / 2 + edge, s / 2 - edge, n + 1); e = [s / 2] * (2 if wall else 1); g = [-sink, d * wall] if wall else [-sink]
        return np.r_[[-x for x in e], i, e], np.r_[g, [9.] * (n + 1), g[::-1]]
    (a, da), (b, db) = line(h, rows), line(w, cols); P = np.zeros((len(a), len(b), 3))
    for i, y in enumerate(a):
        for j, x in enumerate(b):
            k = 1 + (top - 1) * (y / h + .5); z = min(da[i], db[j], d + bulge * (1 - (2 * x / w) ** 2) * (1 - (2 * y / h) ** 2)); P[i, j] = V(*c) + right * x * k + up * y + out * z
    return P
def block(x, y0, y1, z0, z1, edge=.12, ends=(True, True), at=(0, 0, 0), R=None):
    """A box with rounded edges along x: x = list of stations; 8 columns. at, R: where it stands."""
    def sec(px, e, k=0.):
        a, b, c, d = y0 + k, y1 - k, z0 + k, z1 - k
        return [(px, a + e, c), (px, b - e, c), (px, b, c + e), (px, b, d - e), (px, b - e, d), (px, a + e, d), (px, a, d - e), (px, a, c + e)]
    m = ((y0 + y1) / 2, (z0 + z1) / 2); N = []; last = x[-1]
    if ends[0]: N += [[(x[0], *m)] * 8, sec(x[0], edge, edge * .8)]; x = [x[0] + edge * .8] + list(x[1:])
    if ends[1]: x = list(x[:-1]) + [last - edge * .8]
    N += [sec(q, edge) for q in x]
    if ends[1]: N += [sec(last, edge, edge * .8), [(last, *m)] * 8]
    return np.array(N, float) @ (np.eye(3) if R is None else R).T + V(*at)
def turned(profile, cols, c=(0, 0, 0), R=None, start=-90):
    """A lathe body along x: profile [(x, radius)], its middle at c, turned by R."""
    a = np.radians(start + np.arange(cols) * 360 / cols); return np.array([[(x, r * math.cos(t), r * math.sin(t)) for t in a] for x, r in profile]) @ (np.eye(3) if R is None else R).T + V(*c)

# ---------------------------------------------------------------- weights: soft at the joints
def chain(*links):
    """links: (bone, None) first, then (bone, f, a, b): this bone takes over while f(P) goes from a to b."""
    def w(P):
        out = {links[0][0]: np.ones(len(P))}
        for bone, f, a, b in links[1:]: t = step(a, b, f(P)); out = {k: x * (1 - t) for k, x in out.items()}; out[bone] = out.get(bone, 0) + t
        return out
    return w
def solid(bone): return lambda P: {bone: np.ones(len(P))}
def stuck(f, p): return lambda P: {k: np.full(len(P), x[0]) for k, x in f(V(*p)[None]).items()}      # the whole piece moves as the spot p does
X, Y, Z = (lambda P: P[:, 0]), (lambda P: P[:, 1]), (lambda P: P[:, 2])

# ---------------------------------------------------------------- the picture
SIZE, PAD = 1024, 3
def noise(P, scale, seed=0):
    """Smooth value noise in space, 0..1."""
    q = P * scale + 100 + seed * 17.3; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); out = 0
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2]); n = (i + d) @ np.array([374761393, 668265263, 2147483647]) + seed * 1274126177; n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff; n = (n ^ (n >> 16)) % 65536 / 65535.
        out = out + n * np.prod(np.where(d, f, 1 - f), -1)
    return out
def cloud(P, scale, seed=0, n=3): return sum(noise(P, scale * 2 ** i, seed + i) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def blur(a, r):
    if r < .3: return a
    n = int(3 * r) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / r) ** 2); k /= k.sum()
    for ax in (0, 1): p = np.pad(a, [(n, n) if x == ax else (0, 0) for x in range(a.ndim)], 'edge'); a = sum(k[i] * np.take(p, np.arange(i, i + a.shape[ax]), ax) for i in range(2 * n + 1))
    return a

class Canvas:
    """One part's piece of the picture. s, t: way along the rows and the columns in units of length; x, y, z: place on the man; a, b, c: place in the net's own space; col, rough, H (height of the relief) and team (the army's share) are painted."""
    def __init__(c, p, h, w):
        c.p, c.h, c.w = p, h, w; u, v = np.linspace(0, 1, h), np.linspace(0, 1, w); G = p.at(u, v % 1 if p.loop else v)
        if p.loop: N = normals(G[:, :-1], True); N = np.concatenate([N, N[:, :1]], 1)
        else: N = normals(G, False)
        N = N * p.sign; A = p.places[0][0]; c.P = move(A, G); c.N = unit(N @ A[:3, :3].T); c.L = G; c.LN = N
        c.u, c.v = np.meshgrid(u, v, indexing='ij'); c.s, c.t = c.u * p.lu, c.v * p.lv; c.x, c.y, c.z = np.moveaxis(c.P, -1, 0); c.a, c.b, c.c = np.moveaxis(G, -1, 0)
        c.col = np.zeros((h, w, 3)) + .5; c.team = np.zeros((h, w)); c.rough = np.full((h, w), .9); c.H = np.zeros((h, w)); c.glow = np.zeros((h, w, 3)); c.open = 0.; c.all = np.ones((h, w))
    def row(c, i): return c.p.ku[i]
    def rows(c, i, j, soft=.006): return band(c.p.ku[i], c.p.ku[j] if j < len(c.p.ku) else 2, c.u, soft)
    def lay(c, mask, colour, rough=None, rise=0., team=None):
        """Colour a soft mask; rise lifts it a little so that it catches light at its edge."""
        m = np.clip(mask, 0, 1); c.col = mix(c.col, colour, m); c.H = c.H + m * rise; c.team = np.maximum(c.team, np.clip(m * 4, 0, 1)) if team else c.team * (1 - m)             # the army's share reaches a little over the grey, else a pale rim stays
        if rough is not None: c.rough = c.rough + (rough - c.rough) * m
    def normal(c): D = c.P + c.N * c.H[..., None]; n = normals(D[:, :-1], True) if c.p.loop else normals(D, False); n = np.concatenate([n, n[:, :1]], 1) if c.p.loop else n; return n * np.sign((n * c.N).sum(-1, keepdims=True))

def of_one_form(ps):
    """Parts that are the same but for their paint, one in each of several choices of a letter: [{choice: part}]. Everything else stands there alone. The same to a hair and not to the last bit, since numpy does not always add up in the same order."""
    out = []
    for p in ps:
        q = None
        if ':' in (p.only or ''): p.rect = 0, 0, SIZE, SIZE, 0; q = Mesh([p]).pieces()[0]
        twins = next((u for r, like, u in out if r and q and p.only not in u and p.only[0] == next(iter(u))[0] and like == bool(p.like) and np.array_equal(r.tri, q.tri) and all(np.allclose(getattr(r, k), getattr(q, k), 0, 1e-4) for k in ('co', 'normal', 'uv', 'weight'))), None)
        if twins is None: out.append((q, bool(p.like), {p.only: p}))
        else: twins[p.only] = p
    return [u for _, _, u in out]

GRID = 4          # pieces of the picture begin at every fourth point, and so do their shifts: in the next two smaller pictures as well a shift goes by whole points
def pack_rects(ps):
    """Gives each part its piece of the picture, all at the largest scale at which they fit. What several choices have in common but for the paint (`twins`: these choices) lies for each of them in the same order, moved as one (`shift`, in points, against the first of them): so in the file one mesh does for all of them."""
    names = [p.name for p in ps if not p.like]; assert len(set(names)) == len(names), sorted(n for n in names if names.count(n) > 1)
    forms = of_one_form(ps); units = [u for u in forms if not next(iter(u.values())).like]; N = SIZE // GRID; lots = np.random.default_rng(1).normal(0, .25, (32, len(units))); lots[0] = 0; heaps = {}
    for i, u in enumerate(units): heaps.setdefault(tuple(u) if len(u) > 1 else i, []).append(i)
    def sizes(k): return [[-(-(max(8, int(round(x * k * max(p.fine for p in u.values())))) + 1 + 2 * PAD) // GRID) for x in (q.lu, q.lv)] for u in units for q in [next(iter(u.values()))]]
    def fit(size, lot):
        """Forms of several choices first, each heap for its first choice and then the same again for the others; always to where it touches most of what is there. Out: where each part lies, (x, y, height, width, turned) in the picture, and its shift."""
        full = np.ones((N + 2, N + 2), int); full[1:-1, 1:-1] = 0; out = {}; order = lambda i: -max(size[i]) * np.exp(lot[i])
        def touches(h, w, y=0, x=0):
            """For a piece that lies at y, x, moved by -N to N both ways: how much of its border would touch something there, and less than 0 where it cannot lie."""
            n, m = N - h + 1, N - w + 1; S = np.zeros((N + 3, N + 3), int); S[1:, 1:] = full.cumsum(0).cumsum(1); within = lambda a, b, c, d: S[b:b + n, d:d + m] - S[a:a + n, d:d + m] - S[b:b + n, c:c + m] + S[a:a + n, c:c + m]
            touch = within(0, 1, 1, w + 1) + within(h + 1, h + 2, 1, w + 1) + within(1, h + 1, 0, 1) + within(1, h + 1, w + 1, w + 2); out = np.full((2 * N, 2 * N), -99.)
            out[N - y:N - y + n, N - x:N - x + m] = np.where(within(1, h + 1, 1, w + 1) == 0, touch / (2 * (h + w)) - (np.arange(n)[:, None] + np.arange(m)) * 1e-6, -99); return out
        def best(V): at = np.unravel_index(V.argmax(), V.shape); return V[at], int(at[0]) - N, int(at[1]) - N
        def lay(i, c, y, x, h, w, turned_, shift): full[1 + y:1 + y + h, 1 + x:1 + x + w] = 1; out[units[i][c].name] = (x * GRID + PAD, y * GRID + PAD, size[i][0] * GRID - 2 * PAD, size[i][1] * GRID - 2 * PAD, turned_), (shift[1] * GRID, shift[0] * GRID)
        for heap in sorted(heaps.values(), key=lambda g: (len(units[g[0]]) < 2, min(map(order, g)))):
            first, *others = units[heap[0]]; laid = []
            for i in sorted(heap, key=order):
                touch, y, x, h, w, turned_ = max((*best(touches(h, w)), h, w, t) for t, (h, w) in enumerate((size[i], size[i][::-1])) if max(h, w) <= N)
                if touch < 0: return None
                laid.append((i, y, x, h, w, turned_)); lay(i, first, y, x, h, w, turned_, (0, 0))
            for c in others:
                touch, dy, dx = best(sum(touches(h, w, y, x) for _, y, x, h, w, _ in laid))
                if touch < 0: return None
                for i, y, x, *q in laid: lay(i, c, y + dy, x + dx, *q, (dy, dx))
        return out
    lo, hi = 1., 500.
    for _ in range(20): k = (lo + hi) / 2; lo, hi = (k, hi) if sum(len(u) * h * w for u, (h, w) in zip(units, sizes(k))) <= N * N else (lo, k)
    for k in lo * .99 ** np.arange(300):
        laid = next(filter(None, (fit(sizes(k), lot) for lot in lots)), None)
        if laid: break
    for u in forms:
        for p in u.values(): p.rect, p.shift = laid[p.like or p.name]; p.twins = tuple(u) if len(u) > 1 else ()
    of = {p.name: p for p in ps}
    for p in ps:
        if p.twins != of[p.like or p.name].twins: p.shift, p.twins = (0, 0), ()
    print(f'picture: {k:.0f} points a unit')

def blender_mesh(name, co, faces, uv=None, normal=None):
    """Triangles or quads; uv and normal for each corner of `co`."""
    import bpy
    k = faces.shape[1]; me = bpy.data.meshes.new(name); me.vertices.add(len(co)); me.vertices.foreach_set('co', np.asarray(co, np.float32).ravel()); me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.ravel().astype(np.int32))
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', np.arange(0, faces.size, k, dtype=np.int32)); me.polygons.foreach_set('loop_total', np.full(len(faces), k, np.int32))
    if uv is not None: me.uv_layers.new(name='uv').data.foreach_set('uv', np.asarray(uv, np.float32)[faces.ravel()].ravel())
    me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', np.ones(len(faces), bool))
    if normal is not None: me.normals_split_custom_set_from_vertices(np.asarray(normal, float).tolist())
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

KEPT = None          # a file with the shade as Blender traced it last: a quick look takes it from there
TRACED = None          # if Blender traced the shade of the man made last: how open his open parts are, 1 or a little less (only a tenth of him is more open). It stands in his file (`shade` in extras), and test/men.test.ts lets nobody out without it
def occlusion(cs, step_=2, samples=48):
    """Soft shade from the surroundings, traced by Blender on the fine surfaces of the man at rest; one array for each canvas, 1 where it is open. His legs stand a little apart for it. The corners of a face go round as normals() points, outward: the other way round Blender traces him from inside his clothes, and until 1 January 2027 it did: nobody had a real shade, and all were a quarter too dark."""
    if KEPT and os.path.exists(KEPT) and not BLENDER:
        kept = np.load(KEPT); near = lambda n, m: np.minimum(np.arange(n) * m // n, m - 1); return [kept[c.p.name][np.ix_(near(c.h, kept[c.p.name].shape[0]), near(c.w, kept[c.p.name].shape[1]))].astype(float) if c.p.name in kept else np.ones((c.h, c.w)) * .8 for c in cs]
    if not BLENDER: return [np.ones((c.h, c.w)) * .8 for c in cs]
    import bpy
    def mesh(name, items):
        co, F, U, base = [], [], [], 0
        for c, P, flip in items:
            i = np.unique(np.r_[np.arange(0, c.h, step_), c.h - 1]); j = np.unique(np.r_[np.arange(0, c.w, step_), c.w - 1]); a, b = len(i), len(j); q = np.arange(a * b).reshape(a, b) + base
            f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4); co.append(P[np.ix_(i, j)].reshape(-1, 3)); F.append(f[:, ::-1] if flip else f); base += a * b
            e = lambda k, n: k / (n - 1) + np.where(k == 0, -.5, np.where(k == n - 1, .5, 0)) / (n - 1)
            U.append(c.p.uv(np.stack(np.meshgrid(e(i, c.h), e(j, c.w), indexing='ij'), -1).reshape(-1, 2)))
        return blender_mesh(name, np.concatenate(co), np.concatenate(F), np.concatenate(U))
    def apart(c, P, side):
        """Legs stand ten degrees apart."""
        W = c.p.bones(c.L.reshape(-1, 3)); leg = sum((np.broadcast_to(w, c.h * c.w) for k, w in W.items() if k.split('_')[0] in ('leg', 'shin', 'foot', 'toes')), np.zeros(c.h * c.w)).reshape(c.h, c.w, 1); k = -1 if side == '_r' else 1
        R = about('x', 8. * k); q = V(0, .8 * k, 7.5); return P + leg * ((P - q) @ R.T + q - P)
    first, other = [], []
    for c in cs:
        if c.p.only and not c.p.only.endswith(':1'): continue
        for asm, _, side in c.p.places: P = move(asm, c.L); P = P if c.p.space else apart(c, P, side); flip = (c.p.sign < 0) != (np.linalg.det(asm) < 0); (first if side == '_l' else other).append((c, P, flip))
    out = {}
    def trace(first, other):
        objects = [mesh('bake', first)] + ([mesh('rest', other)] if other else []); o = objects[0]; img = bpy.data.images.new('ao', SIZE, SIZE, float_buffer=True, is_data=True); m = bpy.data.materials.new('ao'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; m.node_tree.nodes.active = t; o.data.materials.append(m)
        s = bpy.context.scene
        if s.world is None: s.world = bpy.data.worlds.new('w')
        s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = False; s.cycles.seed = 1; s.world.light_settings.distance = 2.6; s.render.bake.margin = 2
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO')
        px = np.empty(SIZE * SIZE * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(SIZE, SIZE, 4)[..., 0]
        for q in objects: bpy.data.objects.remove(q, do_unlink=True)
        bpy.data.images.remove(img); return px
    def read(px, c):
        x, y, h, w, rot = c.p.rect; a = px[y:y + (w if rot else h), x:x + (h if rot else w)]; a = a.T if rot else a; return blur(np.where(a < .03, .5, a), 1.6)      # wholly hidden ground stays half light: a coarse mesh without the pouch shows it
    px = trace(first, other)
    for c, _, _ in first: out[c.p.name] = read(px, c)
    # The other choices, each by itself in the place of the first
    for only in sorted({c.p.only for c in cs if c.p.only and not c.p.only.endswith(':1')}):
        group = only.split(':')[0] + ':'; mine = [(c, move(asm, c.L), (c.p.sign < 0) != (np.linalg.det(asm) < 0), side) for c in cs if c.p.only == only for asm, _, side in c.p.places]
        px = trace([m[:3] for m in mine if m[3] == '_l'], [q for q in first + other if not (q[0].p.only or '').startswith(group)] + [m[:3] for m in mine if m[3] == '_r'])
        for c, _, _, side in mine: out[c.p.name] = read(px, c)
    if KEPT: np.savez_compressed(KEPT, **{n: a.astype(np.float16) for n, a in out.items()})
    return [out[c.p.name] for c in cs]

def standing(c, N, pose):
    """Normals turned as the man holds himself in `pose`, mean of the sides that share this picture: for the light from above."""
    W = c.p.bones(c.L.reshape(-1, 3)); L = N @ c.p.places[0][0][:3, :3]; up = 0
    for asm, rest, side in c.p.places:
        R = 0
        for k, w in W.items(): k = k.replace('_l', side); M = (pose[k] @ inv(REST[k]))[:3, :3] @ rest[:3, :3]; R = R + np.asarray(w).reshape(-1, 1) * (L.reshape(-1, 3) @ M.T)
        up = up + unit(R).reshape(N.shape) / len(c.p.places)
    return up

DEPTH = [float(x) for x in os.environ.get('DEPTH', '.30,.85,1').split(',')]
def depth(col, team):
    """Cloth, leather and metal get darker, the darker they are, and what is light stays: so light and dark lie far apart on a man, and one finds him on sand, grass and snow. The army's colour stays as it is."""
    light = np.clip(col @ V(.3, .59, .11), 0, 1); k = np.minimum(DEPTH[0] + DEPTH[1] * light, DEPTH[2] if len(DEPTH) > 2 else 1); return col * (k + (1 - k) * team)[..., None]
def vivid(c, army=1.12, strong=1.):
    """From above one knows a man by strong colours, as one did in 2003: on everybody the army's colour gets a little stronger, and red, yellow and orange stay as bright as they are painted, where depth() would take them for dark. Whose page says PLAIN = True was painted without it."""
    team = np.clip(c.team, 0, 1); col = c.col * (1 + (army - 1) * team)[..., None]; much = step(.38, .62, col.max(-1) - col.min(-1)) * (1 - team); light = col @ V(.3, .59, .11)
    return col, c.glow + strong * col * (much * np.clip(1 - DEPTH[0] - DEPTH[1] * light, 0, 1))[..., None]
def finish(cs, pose, plain=False):
    """Shade and put all pieces into the picture: colour, the army's share, roughness. plain: without vivid()."""
    global TRACED
    ao = occlusion(cs); TRACED = round(float(np.percentile(np.concatenate([a.ravel() for a in ao]), 90)), 2) if BLENDER or KEPT and os.path.exists(KEPT) else None
    if TRACED is not None and TRACED < .8: raise ValueError(f'nothing of him is more open than {TRACED}: was his shade traced from inside his clothes?')
    C = np.zeros((SIZE, SIZE, 3)) + rgb(96, 98, 70); T = np.zeros((SIZE, SIZE)); R = np.full((SIZE, SIZE), .9)
    for c, a in zip(cs, ao):
        up0, up = standing(c, c.N, pose), standing(c, c.normal(), pose); sun = V(.35, .1, .93); sky = .5 + .5 * up[..., 2]; a = c.open + (1 - c.open) * np.clip(a, 0, 1)
        fold = np.clip((up - up0) @ sun, -.8, .8); dent = np.clip((c.H - blur(c.H, 5)) * 9, -.35, .2)
        shade = (.62 + .57 * a) * (.80 + .27 * sky) * (1 + .75 * fold) * (1 + .5 * dent)
        if not c.p.space: shade = shade * (.93 + .10 * step(0, 12, c.z))                       # lighter above, heavier below
        deep = np.clip(1 - shade, 0, 1)[..., None]; paint, glow = (c.col, c.glow) if plain else vivid(c); col = depth(paint * shade[..., None] * (1 - deep * V(.02, .05, .0) * 1.5), c.team) + glow * (.4 + .6 * a[..., None])
        x, y, h, w, rot = c.p.rect; wrap = lambda q: np.pad(q, [(PAD, PAD)] * 2 + [(0, 0)] * (q.ndim - 2), 'edge'); put = lambda q: wrap(q.swapaxes(0, 1) if rot else q); H, W = ((w, h) if rot else (h, w)); sl = (slice(y - PAD, y + H + PAD), slice(x - PAD, x + W + PAD))
        C[sl] = put(np.clip(col, 0, 1)); T[sl] = put(c.team); R[sl] = put(c.rough)
    return C, T, R
def png(a):
    """The bytes of a picture of 0..1, its first row below."""
    a = np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)[::-1]; h, w = a.shape[:2]; k = 0 if a.ndim == 2 else {3: 2, 4: 6}[a.shape[2]]; raw = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1).tobytes()
    chunk = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d)); return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, k, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b'')

def webp(a, quality=QUALITY):
    """The same as WebP, a sixth as large; (type, bytes). Who is wholly transparent there loses his colour, so the army's share begins at 1 of 255."""
    a = np.dstack([a[..., :3], np.maximum(a[..., 3:], 1 / 255)])
    if not BLENDER:
        try: from PIL import Image
        except ImportError: return 'image/png', png(a)
        import io; f = io.BytesIO(); Image.fromarray(np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)[::-1]).save(f, 'WEBP', quality=quality, method=6); return 'image/webp', f.getvalue()
    import bpy, tempfile
    i = bpy.data.images.new('colour', a.shape[1], a.shape[0], alpha=True); i.alpha_mode = 'CHANNEL_PACKED'; i.pixels.foreach_set(a.astype(np.float32).ravel()); i.file_format = 'WEBP'; f = os.path.join(tempfile.mkdtemp(), 'colour.webp'); i.save(filepath=f, quality=quality); b = open(f, 'rb').read(); os.remove(f); os.rmdir(os.path.dirname(f)); return 'image/webp', b

# ---------------------------------------------------------------- paint: cloth
ARMY = rgb(220, 220, 216)          # the army's colour is multiplied onto this light grey
def camo(c, base, light, dark, size=.62, seed=3, k=.75):
    """Large soft blotches, close to each other in brightness."""
    n = cloud(c.P * V(1, 1, .7), size, seed, 2); m = cloud(c.P * V(1, 1, .7), size * 1.1, seed + 9, 2); col = mix(np.broadcast_to(base, c.P.shape), light, k * step(.53, .61, n)); return mix(col, dark, k * step(.56, .64, m))
def folds(c, at, reach, n, amp=.05, width=.11, length=1.2, slope=(-.3, .3), side=None, seed=1, along=None, bend=.12):
    """Single soft folds, each with a round back and a narrower valley below it, strewn over a zone. at, reach: where along the part; side: (from, to) round it in parts of a turn; slope: how steeply they climb as they go round."""
    g = np.random.default_rng(seed); s = c.s if along is None else along; L = c.p.lv; lo, hi = side or (0, 1)
    for k in range(n):
        s0 = at + reach * (2 * (k + g.uniform(.15, .85)) / n - 1); t0 = g.uniform(lo, hi) * L; sl = g.uniform(*slope); le = length * g.uniform(.6, 1.2); w = width * g.uniform(.8, 1.35); a = amp * g.uniform(.6, 1.1)
        t = c.t - t0; t = (t + L / 2) % L - L / 2 if c.p.loop else t
        d = s - s0 - sl * t - g.uniform(-bend, bend) * t * t; taper = np.exp(-(t / le) ** 4) * (1 - .3 * np.abs(t / le).clip(0, 1)); c.H += a * taper * (np.exp(-(d / w) ** 2) - .75 * np.exp(-((d - 1.5 * w) / (.75 * w)) ** 2))
def drape(c, amp=.03, scale=.9, stretch=(1, 1, .45), seed=5):
    """Long quiet waves all over a piece of cloth."""
    c.H += amp * 2 * (cloud(c.P * V(*stretch), scale, seed, 2) - .5)
def seam(c, d, width=.03, depth=.018, dark=.10):
    """A sewn line where d = 0."""
    m = np.exp(-(d / width) ** 2); c.H -= depth * m; c.col = c.col * (1 - dark * m[..., None])
def edge_of(c, inset=0.):
    """Distance from the border of an open piece, in units."""
    return np.minimum(np.minimum(c.s, c.p.lu - c.s), np.minimum(c.t, c.p.lv - c.t)) - inset
def light(c, k):
    """The one broad soft light on painted metal."""
    c.col = c.col * (1 + k * step(.2, 1, c.LN[..., 2]) - k * .4 * step(0, -1, c.LN[..., 2]))[..., None]
def glass(c, m, y, z, r, deep=rgb(26, 40, 52), edge=rgb(62, 92, 104), gleam=.5):
    """A lens looking along x, its middle at y, z; m: where on the part."""
    d = np.hypot(c.b - y, c.c - z) / r; c.lay(m, mix(np.broadcast_to(deep, c.P.shape), edge, step(.9, .1, d)), .06); c.glow += (m * (1 - step(.10, .46, np.hypot(c.b - y - .38 * r, c.c - z - .40 * r) / r)) * gleam)[..., None] * V(.8, .95, 1)
def plain(colour, rough=.9): return lambda c: c.lay(c.all, colour, rough)

# ---------------------------------------------------------------- the mesh and the file
class Mesh:
    """Corners at rest with normals, picture coordinates and weights for all bones; triangles."""
    def __init__(m, ps):
        co, tri, nor, uvs, flat, wts, m.count, m.runs, m.parts = [], [], [], [], [], [], {}, [], ps
        for p in ps:
            m.runs.append((sum(map(len, co)), sum(map(len, tri))))          # where the corners and the triangles of each part begin
            net, u, v = p.net, p.ku, p.kv; fine = p.at(np.linspace(0, 1, 161), np.linspace(0, 1, 160, endpoint=not p.loop)); N = normals(fine, p.loop) * p.sign
            iu = np.rint(u * 160).astype(int); iv = np.rint(v * (160 if p.loop else 159)).astype(int) % 160; N = N[np.ix_(iu, iv)]
            if p.loop: net = np.concatenate([net, net[:, :1]], 1); N = np.concatenate([N, N[:, :1]], 1); v = np.r_[v, 1.]
            pole = [np.ptp(net[i], axis=0).max() < 1e-6 for i in range(len(u))]
            for i, q in enumerate(pole):
                if q: N[i] = unit(N[i][:-1].mean(0) if p.loop else N[i].mean(0))
            nr, nc = net.shape[:2]; F = []
            for i in range(nr - 1):
                for j in range(nc - 1):
                    a, b, d, e = i * nc + j, i * nc + j + 1, (i + 1) * nc + j, (i + 1) * nc + j + 1
                    if pole[i]: F.append((a, e, d))
                    elif pole[i + 1]: F.append((a, b, d))
                    elif np.linalg.norm(net[i, j] - net[i + 1, j + 1]) <= np.linalg.norm(net[i, j + 1] - net[i + 1, j]): F += [(a, b, e), (a, e, d)]
                    else: F += [(a, b, d), (b, e, d)]
            F = np.array(F); Pn, Nn = net.reshape(-1, 3), N.reshape(-1, 3); g = np.cross(Pn[F[:, 1]] - Pn[F[:, 0]], Pn[F[:, 2]] - Pn[F[:, 0]]); ok = np.linalg.norm(g, axis=1) > 1e-5; F, g = F[ok], g[ok]
            if (g * Nn[F].mean(1)).sum() < 0: F = F[:, ::-1]
            UV = np.stack(np.meshgrid(u, v, indexing='ij'), -1)
            for i, q in enumerate(pole):
                if q and p.point: UV[i, :, 1] = .5; F[(F // nc) == i] = i * nc     # a closed end is one single corner
            use, F = np.unique(F, return_inverse=True); F = F.reshape(-1, 3); Pn, Nn, UV = Pn[use], Nn[use], UV.reshape(-1, 2)[use]
            for _, rest, side in p.places:
                base = sum(len(x) for x in co); W = {k.replace('_l', side): np.broadcast_to(x, len(Pn)) for k, x in p.bones(Pn).items()}
                co.append(move(rest, Pn)); nor.append(unit(Nn @ rest[:3, :3].T)); tri.append((F[:, ::-1] if np.linalg.det(rest[:3, :3]) < 0 else F) + base); uvs.append(p.uv(UV)); flat.append(p.uv(UV, moved=False)); wts.append((base, W))
            m.count[p.name] = len(F) * len(p.places)
        m.co, m.tri, m.normal, m.uv, m.flat = map(np.concatenate, (co, tri, nor, uvs, flat)); full = np.zeros((len(m.co), len(NAMES)))
        for base, W in wts:
            for k, x in W.items(): full[base:base + len(x), NAMES.index(k)] += x
        cut = np.sort(full, 1)[:, -4][:, None]; full = np.where((full >= cut) & (full > .01), full, 0); m.weight = full / full.sum(1, keepdims=True)          # four bones at most
    def pieces(m):
        """Each part by itself, its places in the picture as its first twin has them."""
        ends = m.runs[1:] + [(len(m.co), len(m.tri))]; return [Piece(m.co[a:c], m.tri[b:d] - a, m.normal[a:c], m.flat[a:c], m.weight[a:c]) for (a, b), (c, d) in zip(m.runs, ends)]
    def posed(m, pose):
        """Places and normals when the bones stand as `pose` says: {bone: matrix}"""
        D = np.array([pose[n] @ inv(REST[n]) for n in NAMES]); M = np.einsum('vb,bij->vij', m.weight, D); return np.einsum('vij,vj->vi', M[:, :3, :3], m.co) + M[:, :3, 3], unit(np.einsum('vij,vj->vi', M[:, :3, :3], m.normal))

class Piece:
    """Corners and triangles for a file."""
    def __init__(p, co, tri, normal, uv, weight): p.co, p.tri, p.normal, p.uv, p.weight = co, tri, normal, uv, weight
    @staticmethod
    def of(all_): first = np.cumsum([0] + [len(p.co) for p in all_]); return Piece(*(np.concatenate([p.tri + n if k == 'tri' else getattr(p, k) for p, n in zip(all_, first)]) for k in ('co', 'tri', 'normal', 'uv', 'weight')))
def write_glb(path, meshes, colour, rough, material, extras=None):
    """meshes: {name: Mesh}. glTF has Y up: (x, y, z) -> (x, z, -y)."""
    lay = lambda P: np.c_[P[:, 0], P[:, 2], -P[:, 1]]; out = bytearray(); views, acc = [], []
    def store(b): views.append(dict(buffer=0, byteOffset=len(out), byteLength=len(b))); out.extend(b); out.extend(bytes(-len(out) % 4)); return len(views) - 1
    def put(a, kind, dtype, bounds=False, **k):
        a = np.ascontiguousarray(a, dtype); d = dict(bufferView=store(a.tobytes()), componentType={'<f4': 5126, '<u2': 5123, 'u1': 5121}[dtype], count=len(a), type=kind, **k)
        if bounds: d.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        acc.append(d); return len(acc) - 1
    Q = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]); world = {n: Q @ M for n, M in REST.items()}; nodes = []
    for i, n in enumerate(NAMES):
        M = inv(world[PARENT[n]]) @ world[n] if PARENT[n] else world[n]; R = M[:3, :3]; w = math.sqrt(max(0, 1 + np.trace(R))) / 2
        if w > .1: q = [(R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w), w]
        else: raise ValueError(f'{n} is turned by half a circle')
        node = dict(name=n, translation=[round(float(x), 6) + 0. for x in M[:3, 3]], rotation=[round(float(x), 7) + 0. for x in q]); kids = [NAMES.index(k) for k in NAMES if PARENT[k] == n]
        if kids: node['children'] = kids
        nodes.append(node)
    skin = dict(joints=list(range(len(NAMES))), skeleton=0, inverseBindMatrices=put(np.array([inv(world[n]).T.ravel() for n in NAMES]), 'MAT4', '<f4')); made, shifts, had = [], {(0, 0): 0}, {}
    def primitive(m):
        order = np.argsort(-m.weight, 1, kind='stable')[:, :4]; w = np.take_along_axis(m.weight, order, 1); b = np.floor(w * 255 + .5).astype(int); b[:, 0] += 255 - b.sum(1)
        return dict(attributes=dict(POSITION=put(lay(m.co), 'VEC3', '<f4', True), NORMAL=put(lay(m.normal), 'VEC3', '<f4'), TEXCOORD_0=put(np.c_[m.uv[:, 0], 1 - m.uv[:, 1]], 'VEC2', '<f4'), JOINTS_0=put(np.where(b > 0, order, 0), 'VEC4', 'u1'), WEIGHTS_0=put(b, 'VEC4', 'u1', normalized=True)), indices=put(m.tri.ravel(), 'SCALAR', '<u2'), material=0)
    for name, m in meshes.items():          # what several choices have in common but for the paint is a piece by itself and stands here once, for all of them. The material of each says where in the picture its own paint lies
        alike, prims = {}, []
        for p, q in zip(m.parts, m.pieces()) if any(p.twins for p in m.parts) else (): alike.setdefault((p.twins, p.shift), []).append(q)
        for (twins, shift), all_ in sorted(alike.items(), key=lambda q: len(q[0][0])):
            one = had.get(twins) or primitive(Piece.of(all_)); prims.append(dict(one, material=shifts.setdefault(shift, len(shifts))))
            if twins: had[twins] = one
        prims = prims or [primitive(m)]
        made.append(dict(name=name, primitives=prims)); nodes.append(dict(name=name, mesh=len(made) - 1, skin=0))
    kind, paint = webp(colour); webp_ = ['EXT_texture_webp'] * (kind == 'image/webp'); images = [dict(name=f'{material}-colour', mimeType=kind, bufferView=store(paint), extras=dict(quality=QUALITY)), dict(name=f'{material}-rough', mimeType='image/png', bufferView=store(png(rough)))]
    json_ = dict(asset=dict(version='2.0', generator='tools/models/men'), scene=0, scenes=[dict(nodes=[0] + list(range(len(NAMES), len(nodes))), **(dict(extras=extras) if extras else {}))], nodes=nodes, skins=[skin], meshes=made, materials=[dict(name=f'{material}_army', doubleSided=True, pbrMetallicRoughness=dict(baseColorTexture=dict(index=0, **moved), metallicRoughnessTexture=dict(index=1, **moved), metallicFactor=0)) for x, y in shifts for moved in [dict(extensions=dict(KHR_texture_transform=dict(offset=[x / SIZE, -y / SIZE]))) if x or y else {}]],
                 textures=[dict(source=0) if kind == 'image/png' else dict(extensions=dict(EXT_texture_webp=dict(source=0))), dict(source=1)], **{k: v for k, v in (('extensionsUsed', webp_ + ['KHR_texture_transform'] * (len(shifts) > 1)), ('extensionsRequired', webp_)) if v}, images=images, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(out))])
    j = json.dumps(json_, separators=(',', ':')).encode(); j += b' ' * (-len(j) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, len(j) + len(out) + 28) + struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
