# The indicator that somebody has left on: python3 tools/models/things/indicator.py OUT.glb. One small lamp for every ground vehicle that a hijacker has taken, which the drawing hangs onto it (the owner, 2 January 2027: "left the indicator on"; no vehicle is built anew for it).
# An orange glass as large as a head in a dark rim on a short foot. The foot stands at 0/0/0, X is ahead, Y to the left, Z up, one unit is one of the game's; it looks ahead and up, so one sees it from all sides. Two meshes: `indicator`, the lamp with its glass dull, and `z:1 indicator`, the glass alight, a little larger, so it covers the other
# one while it is there: what blinks is that one. It shines by day too (`always`). No pictures: plain colours.
import json, math, os, struct, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
import smaller

COLS, LEAN, RISE = 10, 40, .78          # corners round it; how far its axis leans ahead, in degrees; how high the middle of its rim stands
RIM, DULL, LIT = 0, 1, 2
MATERIALS = [dict(name='rim', pbrMetallicRoughness=dict(baseColorFactor=[.035, .032, .03, 1], metallicFactor=0, roughnessFactor=.7)), dict(name='glass', pbrMetallicRoughness=dict(baseColorFactor=[.50, .15, .012, 1], metallicFactor=0, roughnessFactor=.35)),
             dict(name='glass alight', pbrMetallicRoughness=dict(baseColorFactor=[1, .36, .02, 1], metallicFactor=0, roughnessFactor=.5), emissiveFactor=[1, .40, .03], extras=dict(always=.9))]

def lathe(profile):
    """A round body about Z: (height, radius) from below to above, its faces flat along it where two places are the same."""
    p = np.array(profile, float); a = np.arange(COLS) * 2 * np.pi / COLS; ring = np.c_[np.cos(a), np.sin(a), 0 * a]; d = np.diff(p, axis=0); n = np.c_[d[:, 0], -d[:, 1]]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); at, no, tri = [], [], []
    for i in range(len(p) - 1):
        base = len(at) * COLS
        for k in (i, i + 1):
            sides = [q for q in (i - 1, i) if k == i and 0 <= q] + [q for q in (i, i + 1) if k == i + 1 and q < len(n)]; m = sum(n[q] for q in sides if n[q] @ n[i] > .6); m = m / np.linalg.norm(m); at.append(ring * p[k, 1] + (0, 0, p[k, 0])); no.append(ring * m[0] + (0, 0, m[1]))
        for j in range(COLS):
            a_, b, c, e = base + j, base + (j + 1) % COLS, base + COLS + (j + 1) % COLS, base + COLS + j
            if p[i, 1] > 1e-6: tri.append((a_, b, c if p[i + 1, 1] > 1e-6 else e))
            if p[i + 1, 1] > 1e-6: tri.append((a_, c, e))
    return np.concatenate(at), np.concatenate(no), np.array(tri)
def stood(mesh): at, no, tri = mesh; t = math.radians(LEAN); R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]]); return at @ R.T + (0, 0, RISE), no @ R.T, tri

glass = [(.12, .80), (.48, .70), (.74, .42), (.84, 0)]
PARTS = {'indicator': [(RIM, lathe([(0, .34), (.5, .26)])), (RIM, stood(lathe([(-.42, 0), (-.36, .5), (-.1, 1.02), (.2, 1.02), (.2, .80)]))), (DULL, stood(lathe(glass)))], 'z:1 indicator': [(LIT, stood(lathe([(h + .03 * (r < .5), r + .035 if r else 0) for h, r in glass])))]}

def write(path):
    out, views, acc, made = bytearray(), [], [], []
    def put(a, dtype, kind, **more): a = np.ascontiguousarray(a, dtype); views.append(dict(buffer=0, byteOffset=len(out), byteLength=a.nbytes)); out.extend(a.tobytes()); out.extend(bytes(-len(out) % 4)); acc.append(dict(bufferView=len(views) - 1, componentType={'<f4': 5126, '<u2': 5123}[dtype], count=len(a), type=kind, **more)); return len(acc) - 1
    lay = lambda P: np.c_[P[:, 0], P[:, 2], -P[:, 1]].astype('<f4')
    for name, all_ in PARTS.items(): made.append(dict(name=name, primitives=[dict(attributes=dict(POSITION=put(lay(at), '<f4', 'VEC3', min=lay(at).min(0).tolist(), max=lay(at).max(0).tolist()), NORMAL=put(lay(no), '<f4', 'VEC3')), indices=put(tri.ravel(), '<u2', 'SCALAR'), material=m) for m, (at, no, tri) in all_]))
    text = json.dumps(dict(asset=dict(version='2.0', generator='tools/models/things'), scene=0, scenes=[dict(nodes=list(range(len(made))), extras=dict(replaces='indicator'))], nodes=[dict(name=m['name'], mesh=i) for i, m in enumerate(made)], meshes=made, materials=MATERIALS, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(out))]), separators=(',', ':')).encode(); text += b' ' * (-len(text) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, len(text) + len(out) + 28) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
    smaller.file(path); print(path, os.path.getsize(path), 'bytes,', {n: sum(len(t) for _, (_, _, t) in q) for n, q in PARTS.items()}, 'triangles')

if __name__ == '__main__': write(sys.argv[1])
