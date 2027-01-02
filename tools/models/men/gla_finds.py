# The wardrobe of the GLA's people: with them no two are alike, and what they wear was at hand. Faces, what is on a head, above, below and on the feet are pieces that go together in every mixture, each in a letter of its own; a man's page has a table of them and takes them with one line, `dress(m, TABLE)` (docs/men.md, "No two quite alike").
# The owner, 2027-01-02: "we can aboslutely have a high baseline of variety for the GLA. Like the angry mob, or a worker in short shorts, some dudes with beards".
#
# So that every mixture sits right: whatever lies on a trunk lies on the same trunk (body.trunk), and nothing on a head comes nearer to it than his hair, which goes with his face. What shows skin brings that skin along, so nobody's legs depend on his shoes; all of a kind have one skin. Each piece carries as much of the army's
# colour as those with which it takes turns. Apart from it nothing large is a warm red-brown or orange: on orange sand that took a blue army's men for those of a red one. Sand, olive, grey, dark blue, white and faded tones instead.
import contextlib
from gla_street_parts import *
import mob_parts as mob, people_parts as folk, suits_parts as suits, finds

@contextlib.contextmanager
def worn_as(m, only, tag):
    """What is made in here is a choice of its own, and its parts have names of their own."""
    was, first = m.only, len(m.parts); m.only = only; yield; m.only = was; new = m.parts[first:]; names = {p.name for p in new}
    for p in new:
        p.only = only
        if p.like in names: p.like += tag
        p.name += tag
        if p.name.split('-')[0] not in ('glasses', 'visor'): repaint(p, lambda c: setattr(c, 'rough', np.full_like(c.rough, .9)))          # all of it is as dull as cloth, and the second picture, which says so, weighs nothing
def dress(m, table):
    """table: {letter: (its word in the file, [(which, what it is, how it is made), ...])}. which: 1, 2, ... take turns, '5/25' is on one in 25."""
    for letter, (_, all_) in table.items():
        for which, _, make in all_:
            with worn_as(m, f'{letter}:{which}', f'-{letter}{str(which).split("/")[0]}'): make(m)
def lighter(m, carries, most, keep={}, **k):
    """mob_parts.lighter, by which the same form stays the same in every choice."""
    first, twins = {}, []
    for p in m.parts: q = first.setdefault((p.net.tobytes(), len(p.places), p.loop, p.flat), p); q is p or twins.append((p, q, q.ku, q.kv))
    everything, m.parts = m.parts, list(first.values()); mob.lighter(m, carries, most, keep={p.name: {**dict(arm=1.5), **keep}.get(p.name.split('-')[0], 1.) for p in m.parts}, **k); m.parts = everything
    for p, q, ku, kv in twins: rows, cols = (list(np.searchsorted(a, b - 1e-9)) for a, b in ((ku, q.ku), (kv, q.kv))); (len(rows), len(cols)) == (len(ku), len(kv)) or mob.fewer(p, rows, cols)
words = lambda table: {letter: (word, *(what for _, what, _ in all_)) for letter, (word, all_) in table.items()}          # for his CHOICES
def with_(f, *a, **k): return lambda m: f(m, *a, **k)

# ---------------------------------------------------------------- faces
# Two forms of head are behind them all, one with a full beard and one without, and one cut of hair: in a file a form stands once, and each face that is painted on it costs little.
def in_daylight(make):
    """One looks at them from above, past hat and brow, and a face that lies in their shade is a dark spot. So none of that shade is painted on it, and beard and skin stand off from each other."""
    def face(m, *a, **k):
        first = len(m.parts); make(m, *a, **k); [repaint(p, lambda c: (setattr(c, 'open', np.maximum(c.open, .9)), setattr(c, 'col', np.clip(c.col * 1.10, 0, 1)))) for p in m.parts[first:]]
    return face
SHAVEN = dict(jaw=.99, cheek=1.1, nose=1.06)          # one form for six: a broader jaw for some of them was less than a hundredth of a man's height, and cost a head more
def crop_of(m, colour, tint=None, **k):
    """His hair, so thin that every cap and cloth has room over it."""
    return folk.hair(m, colour=colour, tint=tint, **{**dict(rim=(13.96, 13.95, 13.90, 13.56, 13.36, 13.12, 12.98, 12.94), thick=.55, high=-.10, parting=.28), **k})
GREY = rgb(112, 104, 98), rgb(150, 142, 132), rgb(196, 188, 174)
@in_daylight
def full_beard(m, colour=rgb(52, 42, 36), grey=None, tint=None, skin=None): mob.face(m, 'head', full=.85, mood=-.2, colour=colour, grey=grey, skin=skin); crop_of(m, colour if grey is None else grey[1], tint)
@in_daylight
def moustache(m, colour=rgb(44, 36, 32), skin=None): folk.somebody(m, **SHAVEN, shaven=.35, moustache=1., mood=0, hair=colour, skin_=skin); crop_of(m, colour)
@in_daylight
def stubble(m, colour=rgb(58, 46, 40), skin=None): folk.somebody(m, **SHAVEN, shaven=1., age=.55, mood=-.2, hair=colour, skin_=skin); crop_of(m, colour, tint=rgb(120, 110, 102))
@in_daylight
def bald(m, skin=None): folk.somebody(m, **SHAVEN, age=.9, shaven=.25, moustache=.9, grey=rgb(176, 168, 156), hair=rgb(150, 142, 132), mood=.3, crop=14.9, skin_=skin)
@in_daylight
def smooth(m, colour=rgb(40, 32, 30), skin=None): folk.somebody(m, **SHAVEN, shaven=.05, mood=.4, hair=colour, skin_=skin); crop_of(m, colour, tint=rgb(66, 52, 44))
@in_daylight
def long_hair(m, colour=rgb(50, 38, 32), skin=None):
    """Hair down to his shoulders. Above it is as thin as everybody's, so that it comes out below cap and cloth."""
    folk.somebody(m, **SHAVEN, shaven=.5, beard=.75, moustache=.8, mood=.2, hair=colour, skin_=skin); crop_of(m, colour); a = np.linspace(82, 278, 11); t = np.radians(a); ca, sa = np.cos(t), np.sin(t); g = np.random.default_rng(5).uniform(-.16, .16, 11); R = []
    for z, back, side in ((13.62, .90, .80), (13.30, 1.0, .90), (12.85, 1.0, .92), (12.35, .99, .90), (11.95, 1.02, .88)): R.append(np.stack([-.06 + ca * back, sa * side, z + (g + .22 * np.abs(sa)) * (z < 12.1)], 1))
    m.add('mane', np.array(R), chain(('chest',), ('neck', Z, 11.3, 12.2), ('head', Z, 12.1, 12.9)), lambda c: folk.strands(c, colour, rgb(84, 66, 52), 7, .03, .0, None, .8), loop=False, fine=1.1, inside=(0, 0, 12.8))
@in_daylight
def curls(m, colour=rgb(38, 31, 29), skin=None):
    """A thick head of curls. They stand out round his ears and his nape, and below a cap as well."""
    folk.somebody(m, **SHAVEN, shaven=.45, mood=.3, hair=colour, skin_=skin); p = crop_of(m, colour, thick=1.1, parting=None, rim=(13.92, 13.90, 13.86, 13.42, 13.16, 12.92, 12.72, 12.66)); z = p.net[..., 2:]; p.net[..., :2] *= 1 + .05 * step(13.75, 13.45, z) * step(12.6, 12.9, z)
    def paint(c): n = noise(c.P, 6.5, 3); l = noise(c.P, 11., 5); c.lay(c.all, colour, .9); c.H += .16 * (n - .5) + .07 * (l - .5); c.col = c.col * (.62 + .85 * n + .25 * (l - .5))[..., None]
    p.paint = paint

def faces(**k): return 'a', ('face', [(1, 'a full beard', with_(full_beard, **k)), (2, 'an older one, a grey beard', with_(full_beard, rgb(118, 110, 104), GREY, **k)), (3, 'a moustache', with_(moustache, **k)), (4, 'young, curls', with_(curls, **k)), (5, 'bald, a grey moustache', with_(bald, **k)), (6, 'a beard of some days', with_(stubble, **k)), (7, 'young and smooth', with_(smooth, **k)), (8, 'long hair', with_(long_hair, **k))])

# ---------------------------------------------------------------- on his head, and with it what is round his neck
# colour: what it has in place of the army's, for who wears that elsewhere: (usual, light, dark). scarf: its own colours, or False for who has something else round his neck.
def small_scarf(m, colour=None, scarf=None):
    """A cloth round his neck, so low before him that one sees beard and chin from above. The owner named the beards first: of ten men two or three hide theirs, and no more."""
    if scarf is False: return
    colour = scarf or colour; m.scarf(army=colour is None, colour=colour); N = m.part('scarf').net; t = np.radians(np.array(round_(14))); N[..., 2] -= .16 + .34 * np.clip(np.cos(t), 0, 1)[None] * step(11.6, 12.3, N[..., 2]); N[..., 0] += .05 * np.clip(np.cos(t), 0, 1)[None]
def shoulder_cloth(m):
    """A large cloth in the army's colour round neck and shoulders, for who has none on his head."""
    shawl(m, tops(m), wide=1.14, ends=()); N = m.part('shawl').net; t = np.radians(np.array(round_(16))); N[:5, :, 2] -= (.20 + .34 * np.clip(np.cos(t), 0, 1))[None] * np.array([1., 1., .9, .5, .15])[:, None]; N[-2:, :, 2] -= (.10 + .55 * np.clip(-np.cos(t), 0, 1) ** 2)[None]; N[-2:, :, 0] -= (.06 * np.clip(-np.cos(t), 0, 1))[None]
    def end(c): c.lay(c.all, ARMY * .97, .9, team=True); c.H += .05 * np.sin(c.t * 9 + .6 * c.s); drape(c, .03, 1.1, (1, 1, .5), 6); c.lay(band(.14, .26, c.p.lu - c.s, .012), ARMY * .6, .9, team=True)
    lay_on(m, 'shawl-end', tops(m), [(.20, 11.55), (.24, 11.1), (.28, 10.6), (.30, 9.9), (.32, 9.25)], (.70, .84, .92, .96, 1.0), end, (.10, .22, .36, .38, .36))          # its one broad end hangs down before him, over whatever he has there
def turban(m, colour=None, scarf=None):
    """The cloth wound round his head as since 2003, its end behind him, and another one round his neck."""
    m.wrap(army=colour is None, colour=colour); small_scarf(m, colour, scarf)
def turban_over_face(m, colour=None):
    """The same without an end, and the scarf drawn up over mouth and nose."""
    m.wrap(army=colour is None, colour=colour, tail=False); m.scarf(army=colour is None, colour=colour); m.scarf('veil', army=colour is None, colour=colour, face=True); m.parts = [p for p in m.parts if p.name != 'veil']
def tied_behind(m, colour=None, scarf=None):
    """A cloth bound over the head and knotted at the nape; the rest of it hangs down on neck and shoulders."""
    kerchief(m, army=colour is None); [mob.larger(m, n, 1.05) for n in ('kerchief', 'kerchief-knot')]
    if colour is not None: [with_look(m, m.part(n), scarf=colour) for n in ('kerchief', 'kerchief-knot', 'kerchief-fall')]
    small_scarf(m, colour, scarf)
CHECKED = (rgb(232, 226, 206), rgb(240, 236, 222), rgb(206, 198, 176))
def checked_cloth(m, scarf=True):
    """A pale cloth with lines of the army's colour across each other, tied behind; the one round his neck has all of it."""
    tied_behind(m, CHECKED, scarf=False); scarf and small_scarf(m)
    for n in ('kerchief', 'kerchief-knot', 'kerchief-fall'): repaint(m.part(n), lambda c: c.lay(.92 * np.maximum(band(.0, .22, c.s % .50, .014), band(.0, .22, c.t % .50, .014)), ARMY, .9, team=True))
def olive_cap(m, cloth=True, close=1.):
    """An old cap of the army's colour into which four narrow olive pieces have been sewn, since his head is larger than his father's."""
    old_cap(m, OLIVE, scarf=False, close=close); cloth and shoulder_cloth(m); repaint(m.part('cap'), lambda c: c.lay(step(-.68, -.56, np.cos(4 * np.arctan2(c.y, c.x + .05))) * (c.u > c.row(3)), ARMY * .97, .9, team=True)); repaint(m.part('cap-peak'), lambda c: c.lay(c.all, ARMY * .9, .9, team=True))
def grey_woollen(m):
    """A grey woollen hat; its edge that is turned up and a broad ring above it are in the army's colour."""
    woollen_hat(m, GREYISH, scarf=False); shoulder_cloth(m); repaint(m.part('woolly'), lambda c: (c.lay(np.maximum((c.u < c.row(5)) * 1., band(.30, .78, (c.u - c.row(5)) / (1 - c.row(5)), .01)), ARMY, .95, team=True), c.__setattr__('col', c.col * np.where(c.u < c.row(5), .90 + .05 * np.sin(c.v * 2 * np.pi * 34), 1)[..., None])))
def old_cap(m, colour=None, scarf=None, close=1.):
    """An old cap with a soft crown and a peak, washed until only the army's colour was left of it. close: less than 1 for who has a sight before his eye or a pack behind his head."""
    flat_cap(m, army=colour is None, colour=colour); small_scarf(m, colour, scarf)
    for p in (m.part('cap'), m.part('cap-peak')): p.net[..., :2] = V(-.06, 0) + (p.net[..., :2] - V(-.06, 0)) * close
def woollen_hat(m, colour=None, name='woolly', scarf=None):
    """A knitted hat with its edge turned up, pulled down over the ears."""
    a = np.array(m.DOME); t = np.radians(a); cs = np.cos(t); R = []; C = ARMY if colour is None else colour[0]
    for z, k in ((13.52, .92), (13.47, 1.06), (13.50, 1.12), (13.72, 1.13), (13.90, 1.12), (13.95, 1.07), (14.16, 1.05), (14.40, .93), (14.60, .68), (14.72, .36), (14.76, .0)): P = ring((-.07, 0, 0), .90 * k, 1.0 * k, .87 * k, .87 * k, 2.1, a); P[:, 2] = z + (.18 * np.clip(cs, 0, 1) - .24 * np.clip(-cs, 0, 1)) * step(14.3, 13.9, z); R.append(P)
    def knit(c):
        c.lay(c.all, C, .95, team=colour is None); up = c.u < c.row(5); rib = np.sin(c.v * 2 * np.pi * 34); c.H += np.where(up, .030 * rib, .016 * np.sin(c.v * 2 * np.pi * 44) * step(.97, .80, c.u)); c.col = c.col * np.where(up, .90 + .05 * rib, .99)[..., None]; seam(c, c.s - c.p.lu * c.row(5), .05, .04, .22)
        for q in (.30, .52): c.lay(.9 * band(q - .05, q + .05, (c.u - c.row(5)) / (1 - c.row(5)), .01) * (c.u > c.row(5)), C * (.42 if colour is None else 1.5), team=colour is None)
    m.add(name, np.array(R), HEAD, knit, fine=1.2); small_scarf(m, colour, scarf)
def bare_headed(m):
    """Nothing on his head; the cloth lies as a shawl round neck and shoulders, and a strip of it round his brow."""
    shoulder_cloth(m); headband(m)
def headband(m, name='band'):
    """A strip of cloth round his brow, knotted behind, so that the sweat stays out of his eyes."""
    a = np.array(m.DOME); t = np.radians(a); cs = np.cos(t); R = []
    for z, k in ((13.52, .94), (13.53, 1.04), (13.72, 1.08), (13.98, 1.07), (14.10, 1.0), (14.08, .90)): P = ring((-.06, 0, 0), .93 * k, 1.0 * k, .87 * k, .87 * k, 2.1, a); P[:, 2] = z + .14 * np.clip(cs, 0, 1) - .22 * np.clip(-cs, 0, 1); R.append(P)
    def cloth(c): c.lay(c.all, ARMY, .9, team=True); c.H += .03 * np.sin(c.u * 16 + 2 * np.sin(c.v * 12.6)); c.col = c.col * (.92 + .12 * cloud(c.P, 1.2, 6, 2))[..., None]
    m.add(name, np.array(R), HEAD, cloth, fine=1.1)
    for i, s in enumerate((1, -1)): m.add(f'{name}-end{i}', np.array([[(-1.06 - .07 * j + .05 * abs(x), s * (.05 + .09 * j) + x * (.09 + .04 * j), 13.52 - .34 * j) for x in (-1, 0, 1)] for j in range(4)]), HEAD, cloth, loop=False, inside=(-.7, 0, 13.0), **({} if not i else {'like': f'{name}-end0'}))
def straw_hat(m, name='hat'):
    """A hat of straw with a round crown and a brim that has been sat upon, a broad cloth in the army's colour wound about it; another one lies below it and keeps the sun from his neck."""
    kerchief(m); m.parts = [p for p in m.parts if p.name not in ('kerchief', 'kerchief-knot')]; a = np.array(round_(14)); t = np.radians(a); R = []
    for z, r, f in ((13.86, .90, 0), (13.80, 1.02, 0), (13.70, 1.56, .10), (13.72, 1.60, .10), (13.80, 1.52, .10), (13.96, 1.10, .02), (14.34, 1.02, 0), (14.66, .92, 0), (14.84, .62, 0), (14.80, .28, 0), (14.79, 0, 0)): P = ring((-.06 + f, 0, z), r, r, r * .95, r * .95, 2., a); P[:, 2] += (r > 1.3) * (.14 * np.abs(np.sin(t)) ** 2 + .05 * np.sin(t * 3 + 1)); R.append(P)
    net = (np.array(R) - V(0, 0, 13.9)) @ about('y', -7).T + V(0, 0, 13.9)
    def straw(c):
        C = rgb(228, 198, 122); d = np.hypot(c.x + .06, c.y); c.lay(c.all, C, .9); k = c.s / .16; w = c.v * 2 * np.pi; c.col = c.col * (1 - .12 * step(.25, .5, np.abs(k % 1 - .5)) + .10 * (noise(np.stack([np.cos(w) * 9, np.sin(w) * 9, c.s * 1.5], -1), 1., 3) - .5))[..., None]; c.H += .015 * np.cos(k * 2 * np.pi)
        c.lay((1 - step(c.row(3) - .01, c.row(3), c.u)) * .7, C * V(.5, .44, .36)); q = (c.u - c.row(5)) / (c.row(7) - c.row(5)) + .10 * np.sin(w + 1); on = band(.06, .92, q, .03); c.H *= 1 - on; c.lay(on, ARMY, .9, .06, team=True); c.H += on * .03 * np.sin(q * 15 + np.sin(w * 2)); c.col = c.col * (1 - .06 * on * (1 + np.sin(q * 15 + np.sin(w * 2))))[..., None]
    m.add(name, net, HEAD, straw, fine=1.1, inside=(-.06, 0, 14.0))

def army_heads(m_first):
    """What lies on the heads of those whose neck has something else round it, all in the army's colour. m_first: what one has known him by."""
    return 'h', ('hat', [(1, *m_first), (2, 'a woollen hat', with_(woollen_hat, scarf=False)), (3, 'a checked cloth tied behind', with_(checked_cloth, scarf=False)), (4, 'a cloth tied behind', with_(tied_behind, scarf=False))])

# ---------------------------------------------------------------- above
def tops(m):
    """Whatever he may have on above, since what hangs on him lies on the outermost of it."""
    return [p for p in m.parts if p.name.split('-')[0] in ('trunk', 'waistcoat')] or [m.body]
def sleeves(m, hem, cloth, loose=1., lean=.90, name='arm'):
    """Both arms in one skin: a sleeve as far as `hem`, and from there on they are bare. cloth: how the sleeve is painted."""
    S = [(1.00, .45, .45, .5, .5), (1.46, .72, .74, .80, .78), (1.84, .74, .73, .80, .76), (2.30, .69, .68, .73, .71), (2.80, .64, .63, .67, .68), (3.18, .61, .61, .62, .65), (3.50, .58, .58, .60, .62), (3.95, .57, .55, .55, .64), (4.36, .56, .55, .55, .62), (4.84, .55, .55, .57, .56), (5.40, .50, .51, .53, .52), (5.80, .47, .48, .49, .49)]
    A = [(2.70, .52, .55, .57, .55), (3.15, .47, .53, .54, .52), (3.60, .42, .46, .47, .46), (3.95, .40, .41, .41, .45), (4.25, .42, .41, .45, .48), (4.70, .44, .43, .48, .46), (5.20, .38, .38, .42, .39), (5.70, .31, .32, .35, .33), (6.12, .25, .26, .32, .31)]
    at = lambda T, y: [np.interp(y, [q[0] for q in T], [q[i] for q in T]) for i in (1, 2, 3, 4)]; k = lambda y: 1 + (loose - 1) * step(1.6, 2.6, y); z = lambda y: 11.45 + .05 * step(2.4, 1.4, y)
    R = [(y, *(r * k(y) for r in at(S, y))) for y in [q[0] for q in S if q[0] < hem - .2] + [hem - .12, hem]]; n = len(R); R += [(hem - .02, *(r * .86 for r in R[-1][1:]))] + [(y, *(r * (1 + (lean - 1) * step(6.1, 5.2, y)) for r in rs)) for y, *rs in A if y > hem + .15]
    net = limb([((-.05, y, z(y)), a, b, l, r, 2.) for y, a, b, l, r in R], round_(12), ((0, 0, 1), (1, 0, 0)))
    def paint(c):
        on = 1 - step(c.row(n - 1) + .001, c.row(n) + .003, c.u); skin_of(m, c); c.H += .05 * np.exp(-((c.y - 3.0) / .45) ** 2) * step(.1, .8, c.N[..., 0]); col, H, rough, open_ = c.col, c.H * (1 - on), c.rough, c.open; c.H = np.zeros_like(H); cloth(c); drape(c, .03, stretch=(1, .45, 1)); folds(c, .7, .5, 5, .045, .14, .8, (-.5, .5), seed=8)
        if hem > 4.4: el = np.interp(4.12, c.P[:, 0, 1], c.s[:, 0]); folds(c, el, .55, 6, .05, .15, .75, (-.55, .55), (.45, 1.0), 2)
        seam(c, np.where(on > .5, c.y - hem + .18, 9), .03, .02, .12); c.H = H + c.H * on; c.col = mix(col, c.col, on); c.team = c.team * on; c.rough = rough + (c.rough - rough) * on; c.open = open_ * (1 - on)
    return m.add(name, net, W_ARM, paint, both=True, fine=.95)
def striped(c, pale=rgb(240, 232, 210), every=.60, wide=.15):
    """A football shirt: the army's colour with narrow pale stripes, lengthwise on the trunk and across on the arms. It belongs to no club."""
    c.lay(c.all, ARMY, .8, team=True); q = np.abs(c.y); d = np.abs((q + every / 2) % every - every / 2); c.lay(.96 * (1 - step(wide / 2 - .012, wide / 2 + .012, d)), pale, .8)
def open_waistcoat(m, colour): bare_trunk(m, thin_cloth(m)); waist_cord(m); return waistcoat(m, bare_arms(m, lean=.84, paint=bands), colour)
def bands(c): leather = rgb(70, 58, 50); c.lay(band(5.30, 5.85, c.y, .015), leather, .8, .05); [seam(c, c.y - q, .03, .02, .12) for q in (5.40, 5.75)]; c.lay(band(2.62, 2.84, c.y, .015), leather, .8, .04)
def worker_undershirt(m, colour=rgb(240, 214, 150)):
    """An undershirt that was white once."""
    def shirt(c): on = step(8.84, 8.92, c.z); c.H *= 1 - .6 * on; c.lay(on, colour, .9); drape(c, .03, 1.0, (1, 1, .5), 31); folds(c, c.p.lu * c.row(8), .8, 6, .045, .15, .9, (-.6, .6), seed=14); mob.undershirt(m, c)
    bare_trunk(m, thin_cloth(m), shirt); waist_cord(m); bare_arms(m, lean=.84)
def football_shirt(m, hem=7.35, hips=None):
    """It hangs over his trousers."""
    body = m.trunk(vest=False, belt=False, over=lambda c: (striped(c), c.lay(1 - step(7.9, 8.1, c.z), ARMY * .8, .9, team=True), drape(c, .03, 1.0, (1, 1, .5), 31), folds(c, c.p.lu * c.row(8), .8, 6, .05, .15, .9, (-.6, .6), seed=14), c.lay(c.rows(15, 20, .004), rgb(240, 232, 210), .9))); m.skirt(to=hem, flare=1.04, top=8.9); repaint(m.part('skirt'), lambda c: (setattr(c, 'H', c.H * .5), striped(c), c.lay(step(hem + .24, hem + .20, c.z), rgb(240, 232, 210), .9)))
    return sleeves(m, 3.35, lambda c: (c.lay(c.all, ARMY, .8, team=True), c.lay(step(3.08, 3.10, c.y), rgb(240, 232, 210), .9)), loose=1.12, lean=.84)

# For who wears a sash and a belt of cartridges over it all: the same trunk, in another cloth each time. Below the sash it hangs over his trousers.
PALE = rgb(240, 232, 210)
def hung_over(m, cloth, hem, trunk=None):
    """Trunk and skirt of one piece of clothing. cloth: its paint; trunk: more on the trunk alone."""
    m.trunk(vest=False, belt=False, over=lambda c: (cloth(c), drape(c, .03, 1.0, (1, 1, .5), 31), folds(c, c.p.lu * c.row(10), .8, 7, .05, .15, .9, (-.6, .6), seed=14), trunk and trunk(c))); m.skirt(to=hem, flare=1.16 if hem < 6.5 else 1.08); repaint(m.part('skirt'), lambda c: (cloth(c), c.lay(step(hem + .05, hem, c.z), c.col * .8, .9)))
def one_cloth(colour, team=False, k=.14):
    """Plain cloth, washed often."""
    def cloth(c): c.lay(c.all, colour, .92, team=team); c.col = c.col * (1 - k * .5 + k * cloud(c.P * V(1, 1, .6), .9, 8, 2))[..., None]
    return cloth
def waistcoat_on(c, open_=.34):
    """A waistcoat in the army's colour over whatever is there."""
    on = c.rows(7, 15, .004) * (1 - (c.x > 0) * step(-.03, .03, open_ + (c.z - 9.1) * .10 - np.abs(c.y))); c.H *= 1 - .3 * on; c.lay(on, ARMY * .96, .9, .05, team=True)
def his_shoulders(c, until=2.71): on = 1 - step(until - .03, until + .03, c.y + .08 * np.sin(c.v * 12.6)); c.lay(on, ARMY * .96, .9, .03, team=True)
# From afar one finds a rebel by black arms and a black hem between the army's colour above and the yellow shins below, as in 2003 (the real count, 2 January: what has the army's colour round the hips or bare arms costs a tenth and more). So every top is dark there, and they differ where one looks at them from above: breast, back and shoulders.
BLACK_CLOTH = rgb(34, 33, 38)
def dark_sleeves(m, colour=BLACK_CLOTH, upper=None, cuff=True):
    """Two long dark sleeves. upper: more paint, for what he has over them at the shoulder; cuff: yellow ones."""
    cloth = one_cloth(colour); sleeves(m, 5.8, lambda c: (cloth(c), upper and upper(c), cuff and c.lay(band(5.34, 5.84, c.y, .02), YELLOW, .9, .03)), loose=1.12)
def short_sleeve(colour, until=2.95, team=False):
    """A short sleeve over the long ones."""
    def paint(c): on = 1 - step(until - .03, until + .03, c.y); c.lay(on, colour, .9, .05, team=team); seam(c, c.y - until + .16, .03, .03, .14)
    return paint
def shirt_and_waistcoat(m, colour=BLACK_CLOTH, stripes=None):
    """A long dark shirt and over it a waistcoat in the army's colour. stripes: thin pale ones, lengthwise; then his shoulders are bare of it, and a strip of the army's cloth is bound round each arm."""
    plain_ = one_cloth(colour)
    def cloth(c): plain_(c); stripes is not None and c.lay(.9 * step(.72, .90, np.cos(c.y * 15)), stripes, .9)
    def upper(c):
        if stripes is None: return his_shoulders(c)
        c.lay(.9 * step(.72, .90, np.cos(c.v * 2 * np.pi * 8)), stripes, .9); mob.band_on(c, 1.95, 3.35)
    hung_over(m, cloth, 6.1, waistcoat_on); dark_sleeves(m, colour, upper)
def white_shirt(m, colour=rgb(214, 214, 202)):
    """A short-sleeved shirt that was white, over a black one with long sleeves, and the waistcoat open over both."""
    dark = one_cloth(BLACK_CLOTH)
    def white(c): on = c.rows(7, 17, .004); c.lay(on, colour, .9); c.col = c.col * (1 - .16 * cloud(c.P, 1.3, 5, 2))[..., None]; waistcoat_on(c, .34)
    hung_over(m, dark, 6.1, white); dark_sleeves(m, upper=lambda c: (short_sleeve(colour, 2.50)(c), c.lay(band(2.42, 3.62, c.y, .015), ARMY * .97, .9, .03, team=True)))
def on_bare_skin(m):
    """The waistcoat in the army's colour and nothing under it; a strip of its cloth round each arm, and black ones wound round the lower arms."""
    def breast(c): on = (c.x > 0) * step(-.02, .02, .50 + (c.z - 9.1) * .10 - np.abs(c.y)) * (c.z > 8.9); c.lay(c.rows(7, 15, .004), ARMY * .97, .9, team=True); c.H *= 1 - on; c.col = mix(c.col, mob.flesh(c, m.look['skin']), on); c.team = c.team * (1 - on); c.H -= .05 * on; y = np.abs(c.y); c.H += on * (.05 * np.exp(-((y - .5) / .4) ** 4 - ((c.z - 10.8) / .4) ** 4) - .04 * np.exp(-(y / .07) ** 2)); edge = np.abs(.50 + (c.z - 9.1) * .10 - y); seam(c, np.where((c.x > 0) & (on < .5), edge - .12, 9), .025, .02, .14)
    def arm(c): mob.band_on(c, 1.80, 3.15); q = c.y + .10 * np.sin(c.v * 12.6); on = band(3.55, 5.95, q, .02); c.H *= 1 - on; c.lay(on, BLACK_CLOTH, .9, .05); [seam(c, np.where(on > .5, q - w, 9), .05, .04, .2) for w in (3.95, 4.35, 4.75, 5.15, 5.55)]
    hung_over(m, one_cloth(BLACK_CLOTH), 6.1, breast); bare_arms(m, lean=.90, paint=arm)
def undershirt_of_his(m):
    """An undershirt in the army's colour, worn over a black pullover: the nights are cold."""
    dark = one_cloth(BLACK_CLOTH)
    def over(c):          # its neck hangs low and round, two straps go over the shoulders, and below the arms it is cut out (mob_parts.undershirt)
        x, y, z = mob.on_faces(c); y = np.abs(y); low = np.where(x > 0, 11.05, 11.30); neck = np.where(z < low, z - low - .3 * y, .44 * np.sqrt(np.clip((z - low) / .75, 0, 1)) - y); arm = y - 1.24 + .10 * step(10.4, 11.5, z) - 5 * step(10.5, 9.9, z) + .22 * np.exp(-((z - 11.0) / .42) ** 2) * (z > 10)
        d = blur(np.maximum(neck, arm), 1.2); on = (1 - step(-.045, .045, d)) * (c.z > 8.6); c.lay(on, ARMY * .97, .9, .05, team=True); c.lay(on * band(-.17, -.05, d, .03), ARMY * .7, .9, team=True)
    hung_over(m, dark, 6.1, over); dark_sleeves(m, upper=lambda c: mob.band_on(c, 1.85, 3.45), cuff=False)
def tracksuit_top(m):
    """The top of a tracksuit: black from the breast down and along the sleeves, the army's colour above and on the shoulders, between them two pale lines that go on down the arms; a collar that stands up, a zip."""
    dark = rgb(32, 32, 40)
    def cloth(c): z = c.z - .30 * np.abs(c.y); c.lay(c.all, dark, .7); c.lay(step(9.52, 9.55, z), ARMY * .97, .7, team=True); [c.lay(band(q - .05, q + .05, z, .012), PALE, .8) for q in (9.42, 9.24)]
    def front(c): c.lay(c.rows(15, 20, .004), dark, .8); c.lay((c.x > 0) * (1 - step(.035, .05, np.abs(c.y))) * (c.z > 8.8), rgb(206, 204, 196), .5, .02)
    def arm(c): c.lay(c.all, ARMY * .97, .7, team=True); up = np.abs(c.v - .5); c.lay(step(.20, .21, up), dark, .7); [c.lay(band(q - .024, q + .024, up, .006) * (c.y > 1.5), PALE, .8) for q in (.06, .145)]; c.lay(step(4.6, 4.64, c.y), dark, .8)
    hung_over(m, cloth, 6.1, front); sleeves(m, 5.8, arm, loose=1.12)
def army_jacket(m, colour=rgb(44, 54, 38)):
    """An old olive jacket of no army one could name. Its back is gone: a cloth in the army's colour has been sewn in, and so have the shoulders before him."""
    dark = colour * .72; plain_ = one_cloth(colour, k=.2)
    def patched(c):
        y = np.abs(c.y); on = np.maximum(step(.0, -.06, c.x + .15), step(10.50, 10.54, c.z)) * c.rows(7, 15, .004); c.H *= 1 - .3 * on; c.lay(on, ARMY * .97, .9, .03, team=True); seam(c, np.where(c.x > 0, c.y - .05, 9), .03, .03, .25); q = np.maximum(np.abs(y - .74) - .36, np.abs(c.z - 9.90) - .32) + 9 * (c.x < 0); c.lay(1 - step(-.02, .02, q), colour * 1.3, .9, .05); c.lay((1 - step(-.02, .02, q)) * band(9.98, 10.06, c.z, .01), dark)
    hung_over(m, plain_, 6.1, patched); dark_sleeves(m, colour, upper=lambda c: (c.lay(band(1.95, 3.45, c.y, .012), ARMY * .97, .9, .03, team=True), c.lay(band(5.30, 5.42, c.y, .012), dark)), cuff=False)
def his_football_shirt(m):
    """Broad stripes of black and the army's colour, a pale collar, over a black pullover; it belongs to no club."""
    def stripes(c): on = step(-.35, -.25, np.cos(c.y * 6.3)) * (c.z > 7.4); c.lay(c.all, BLACK_CLOTH, .8); c.lay(on, ARMY, .8, team=True)
    hung_over(m, stripes, 6.1, lambda c: c.lay(c.rows(15, 20, .004), PALE, .9)); dark_sleeves(m, upper=short_sleeve(ARMY, 3.15, True))
def sash(m, colour=rgb(207, 205, 46)):
    """A black cloth round his waist with a yellow hem: between the army's colour above and the legs he is black, as in 2003."""
    def cloth(c): c.lay(c.all, BLACK_CLOTH, .9); c.lay(1 - step(8.50, 8.53, c.z + .06 * np.sin(c.v * 12.6 + 1)), colour, .9); folds(c, c.p.lu * .5, .3, 5, .05, .08, 1.2, (-.2, .2), seed=3)
    a = np.array(round_(16)); m.add('sash', np.array([ring((-.03, 0, z), f, b, w, w, 2.3, a) for z, f, b, w in [(8.26, 1.08, 1.16, 1.62), (8.32, 1.22, 1.30, 1.76), (8.76, 1.24, 1.29, 1.74), (9.26, 1.13, 1.15, 1.60), (9.32, .94, .96, 1.42)]]), W_TRUNK, cloth)
def straps(m, colour=rgb(184, 180, 172)):
    """Two broad yellow straps, straight down as in 2003, and between them two pale pouches before him; behind him they frame the army's colour. One knows the rebel by them, whatever he wears below."""
    def strap(c): c.lay(c.all, YELLOW, .8); seam(c, edge_of(c) - .05, .02, .02, .12)
    for name, y in (('strap', 1), ('strap2', -1)): m.over_chest(name, [(y * .98, 9.2), (y * 1.0, 9.8), (y * .97, 10.5), (y * .92, 11.1), (y * .84, 11.9)], .50, strap, back_=[(y * 1.12, 9.2), (y * 1.14, 9.8), (y * 1.10, 10.5), (y * 1.02, 11.1), (y * .88, 11.9)])
    for i, z in enumerate((9.78, 10.52)): m.pouch(f'mag{i}', (1, 0, z), 1.28, .62, .30, colour=colour, flap=.34, tab=False)

# ---------------------------------------------------------------- below
def wide_trousers(m, **k): loose_trousers(m, thin_cloth(m), **k)
# The owner, 2027-01-02: "a worker in short shorts".
def short_shorts(m, hem=6.24):
    """Short shorts, and long socks, both in the army's colour: between them a hand's length of bare thigh and his knees."""
    cloth = thin_cloth(m); a = round_(13); legs = limb([((0, .8, 7.28), .90, 1.04, .84, .74, 2.1), ((.02, .82, 6.95), .87, .96, .88, .70, 2.1), ((.04, .84, 6.64), .87, .91, .90, .70, 2.1), ((.04, .84, hem + .03), .88, .88, .93, .72, 2.1), ((.04, .84, hem), .80, .80, .85, .64, 2.1)], a, ((1, 0, 0), (0, 1, 0))); legs[2:, :, 2] += .20 * np.clip(np.sin(np.radians(np.array(a))), 0, 1)[None] ** 2 * np.array([.4, .8, .8])[:, None]
    def paint(c): cloth(c); drape(c, .04, .8, (1, 1, .35)); folds(c, c.p.lu * .55, .5, 6, .05, .18, .8, (-1, 1), None, 5); seam(c, (c.v - .75) * c.p.lv, .03); seam(c, c.p.lu - c.s - .20, .03, .02); c.lay(.95 * band(.725, .775, c.v, .006) * (c.z < 8.3), rgb(240, 232, 210), .9)
    m.leg = m.add('shorts', np.concatenate([half_of_seat(m, a), legs]), W_TROUSER, paint, both=True)
    R = [(.02, 7.0, .60, .66, .58, .54), (.04, 6.3, .60, .62, .57, .54), (.05, 5.6, .54, .55, .53, .51), (.07, 5.0, .47, .48, .47, .46), (.09, 4.62, .45, .43, .43, .43), (.09, 4.30, .45, .41, .43, .43), (.07, 3.95, .40, .44, .41, .40), (.05, 3.60, .40, .50, .44, .42)]
    def skin(c): skin_of(m, c); c.H += .05 * np.exp(-((c.z - 4.45) / .22) ** 2) * step(.3, .9, c.N[..., 0]); c.H += .05 * np.exp(-((c.z - 5.5) / .5) ** 2 - ((c.y - 1.05) / .2) ** 2) * (c.x > 0); c.col = c.col * (1 - .10 * np.exp(-((c.z - 4.20) / .07) ** 2) * (c.x > .2))[..., None]
    m.add('thigh', limb([((x, .8, z), f, b, l, w, 2.) for x, z, f, b, l, w in R], round_(11), ((1, 0, 0), (0, 1, 0))), W_LEG, skin, both=True, fine=.9)
    R = [(.05, 3.74, .36, .44, .38, .36), (.05, 3.80, .47, .55, .49, .47), (.05, 3.52, .49, .58, .51, .49), (.05, 3.48, .47, .56, .50, .47), (.04, 3.05, .51, .66, .54, .51), (.01, 2.45, .47, .63, .52, .50), (-.03, 1.85, .39, .48, .41, .40), (-.05, 1.35, .37, .43, .39, .38), (-.05, 1.10, .39, .44, .40, .39), (-.05, 1.05, .33, .39, .35, .33)]
    def sock(c): cloth(c); c.H += .020 * np.sin(c.v * 2 * np.pi * 22); folds(c, c.p.lu - .5, .5, 5, .05, .11, 1.1, (-.25, .25), seed=6); up = c.rows(1, 2, .004); [c.lay(band(q - .05, q + .05, c.z, .012), rgb(240, 232, 210), .9) for q in (3.20, 3.00)]
    m.add('sock', limb([((x, .8, z), f, b, l, w, 2.) for x, z, f, b, l, w in R], round_(11), ((1, 0, 0), (0, 1, 0))), W_LEG, sock, both=True, fine=.85)
def one_leg_up(m):
    """The wide trousers, one leg of them rolled up over the knee."""
    wide_trousers(m); p = m.part('trouser'); left_ = finds.left(p); other = m.add('trouser2', limb([((.02, .8, 7.28), .88, 1.02, .80, .74, 2.1), ((.03, .8, 6.5), .74, .76, .72, .66, 2.1), ((.05, .8, 5.4), .70, .71, .70, .64, 2.1), ((.06, .8, 4.55), .68, .66, .66, .62, 2.1), ((.06, .8, 4.52), .80, .78, .78, .73, 2.1), ((.07, .8, 4.16), .80, .78, .78, .73, 2.1), ((.07, .8, 4.13), .60, .58, .58, .55, 2.1)], round_(13), ((1, 0, 0), (0, 1, 0))), W_TROUSER, lambda c: (thin_cloth(m)(c), drape(c, .05, .8, (1, 1, .35)), folds(c, c.p.lu * .5, .8, 6, .05, .18, .9, (-1, 1), None, 5), seam(c, c.z - 4.34, .05, .03, .12)), both=True); other.net = np.concatenate([half_of_seat(m, round_(13)), other.net]); new = Part('trouser2', other.net, W_TROUSER, other.paint, both=True); new.only = other.only; m.parts[m.parts.index(other)] = finds.right(new) if False else new; new.places = new.places[1:]
    knee = m.add('knee', limb([((.07, .8, z), f, b, l, w, 2.) for z, f, b, l, w in ((4.75, .46, .46, .45, .44), (4.30, .45, .41, .43, .43), (3.95, .40, .44, .41, .40), (3.60, .40, .50, .44, .42))], round_(10), ((1, 0, 0), (0, 1, 0))), W_LEG, lambda c: skin_of(m, c), both=True, fine=.8); knee.places = knee.places[1:]

YELLOW = rgb(216, 214, 48)          # lemon: on orange sand a warmer yellow is orange
def bound_shins(m):
    """Grey-blue trousers, and yellow cloth wound round the shins, by which one has known him since 2003."""
    def cloth(c):
        folk.cloth(c, rgb(44, 46, 56), 7, .16); c.lay(step(5.9, 6.2, c.z), rgb(34, 33, 38), .9)          # below his shirt as dark as that, since it is seen there when he bends
        z = c.z + .12 * np.sin(c.v * 2 * np.pi); on = 1 - step(3.95, 4.01, z); c.lay(on, YELLOW, .9, .03); d = (z - 1.0) % .5 - .25; c.H += on * .07 * step(-.25, -.12, d) * (1 - .8 * step(-.1, .25, d)); c.col = c.col * (1 - .16 * on * np.exp(-((np.abs(d) - .25) / .035) ** 2))[..., None]
    legs_of(m, cloth)
def legs_of(m, cloth, to=.66, k=.24):
    """Two straight legs, as close as need be below the shirt that hangs over them and wide below it. All long ones have this one form."""
    leg = folk.trousers(m, cloth, to=to, wide=1.0); N = leg.net; N[..., :2] = V(0, .8) + (N[..., :2] - V(0, .8)) * (1 + k * step(6.1, 4.9, N[..., 2:])); return leg
# All trousers are black or nearly so above the knee, and yellow cloth of some kind is below it: by that one has known him since 2003, and each man stands in his own dark spot, in which dark shins vanish.
def yellow_shins(c, top=3.95, slant=.12):
    """Where it is; it has none of the shade that lies on his legs."""
    z = c.z + slant * np.sin(c.v * 2 * np.pi); on = 1 - step(top - .03, top + .03, z); c.H *= 1 - .6 * on; c.lay(on, YELLOW * 1.06, .9, .04); c.open = np.maximum(c.open, .85 * on); return z, on
def bound_shins(m):
    """Black trousers, and yellow cloth wound round the shins."""
    def cloth(c):
        folk.cloth(c, rgb(38, 40, 48), 7, .16); z, on = yellow_shins(c); d = (z - 1.0) % .5 - .25; c.H += on * .07 * step(-.25, -.12, d) * (1 - .8 * step(-.1, .25, d)); c.col = c.col * (1 - .14 * on * np.exp(-((np.abs(d) - .25) / .030) ** 2))[..., None]
    legs_of(m, cloth)
def jeans(m, blue=rgb(28, 48, 110)):
    """Dark jeans with a pale patch on the knee, tucked into yellow stockings."""
    def cloth(c):
        folk.denim(blue)(c); q = np.maximum(np.abs(c.y - .84) - .32, np.abs(c.z - 4.66) - .34) + 9 * (c.x < .2); on = 1 - step(-.015, .015, q); c.H *= 1 - on; c.lay(on, rgb(176, 204, 232), .95, .03); c.lay(band(-.10, -.055, q, .008) * (np.sin((c.y + c.z) * 46) > .1), rgb(40, 48, 74), .9, .02); yellow_shins(c, 3.85); folds(c, c.p.lu - 1.2, .8, 6, .05, .12, 1., (-.3, .3), seed=8)
    legs_of(m, cloth)
def tracksuit_trousers(m, colour=rgb(34, 34, 42)):
    """Black ones with a yellow stripe down the side, tucked into long yellow football socks with two black rings."""
    def cloth(c):
        folk.cloth(c, colour, 7, .12); side = np.abs(c.v - .75); c.lay(1 - step(.040, .050, side), YELLOW, .8); z, on = yellow_shins(c, 3.95, .04); c.H += on * .015 * np.sin(c.v * 2 * np.pi * 26); [c.lay(band(q - .07, q + .07, z, .012), colour * 1.1, .95) for q in (3.62, 3.34)]
    legs_of(m, cloth)
def laced_legs(m, colour=rgb(24, 46, 36)):
    """Very dark green trousers, yellow cloth round the shins and a dark cord laced crosswise over it."""
    def cloth(c):
        folk.cloth(c, colour, 7, .16); z, on = yellow_shins(c, 4.05, .05); w = (c.v * 2) % 1; cord = np.minimum(*(np.abs((c.z * .62 + e * w) % 1 - .5) for e in (1, -1))); k = on * (1 - step(.018, .034, cord)); c.lay(k, rgb(96, 82, 50), .9, .04); c.lay(band(3.92, 4.08, z, .01), rgb(58, 50, 40), .9, .03)
    legs_of(m, cloth)
def striped_trousers(m, colour=rgb(36, 38, 50), pale=rgb(150, 160, 176)):
    """The trousers of his pyjamas, dark with thin pale stripes, and yellow socks."""
    def cloth(c):
        folk.cloth(c, colour, 7, .12); c.lay(.85 * step(.80, .94, np.cos(c.v * 2 * np.pi * 9)), pale, .9); z, on = yellow_shins(c, 3.75, .05); c.lay(band(3.45, 3.60, z, .012), PALE, .95); c.H += on * .015 * np.sin(c.v * 2 * np.pi * 26)
    legs_of(m, cloth)

# ---------------------------------------------------------------- for who has clothes of his own: the same form in other cloth
JEANS, OLIVE, BLACK, GREY_BLUE, GREEN = (tuple(c * k for k in (1., 1.16, .80)) for c in (rgb(48, 78, 146), rgb(84, 92, 56), rgb(38, 38, 46), rgb(76, 90, 116), rgb(44, 82, 62)))
SAND, WASHED, GREYISH = (tuple(c * k for k in (1., 1.10, .84)) for c in (rgb(206, 186, 140), rgb(168, 186, 200), rgb(92, 96, 106)))
def only(m, make, *names):
    """What `make` makes, but of its parts only these."""
    first = len(m.parts); make(); m.parts = m.parts[:first] + [p for p in m.parts[first:] if p.name in names]
def dyed(m, names, colours, stripe=None):
    """These parts out of cloth of these colours (base, light, dark). stripe: two lines of this colour down their outer side."""
    for n in names:
        with_look(m, m.part(n), cloth=colours)
        if stripe is not None: repaint(m.part(n), lambda c: [c.lay(band(q - .022, q + .022, np.abs(c.v - .75), .006), stripe, .9) for q in (.035, .11)])

# ---------------------------------------------------------------- on his feet
def dusty(m):
    """The dust of the road lies pale on bare feet and shins: dark ones vanish in his own shadow."""
    for n in ('foot', 'shin'): repaint(m.part(n), lambda c: (setattr(c, 'col', mix(c.col, rgb(232, 206, 160), .55 * (.7 + .6 * cloud(c.P, 1.6, 9, 2)) * step(3.2, 1.6, c.z))), setattr(c, 'open', np.maximum(c.open, .7))))
def bare(m, below=3.05): mob.sandals(m, below=below); m.part('foot').paint = lambda c: mob.bare_toes(m, c)
def dusty_feet(m): bare(m); dusty(m)
def dusty_sandals(m, leather=rgb(224, 204, 158)): sandals(m, leather); dusty(m)
def sandals(m, leather=rgb(112, 74, 44), below=3.05): mob.sandals(m, below=below, leather=leather)
def slippers(m, colour=rgb(222, 206, 166), below=3.05):
    """Slippers of rubber with one broad strap."""
    mob.sandals(m, below=below, leather=colour); old = m.part('foot')
    def paint(c):
        mob.bare_toes(m, c); q = c.x - .16 + .2 * (c.y - .8); on = band(.30, 1.12, q, .02) * step(.12, .2, c.z); c.H *= 1 - on; c.lay(on, colour, .6, .08); c.lay(on * band(.55, .87, q, .012), colour * .55, .6, .01); c.lay(1 - step(.12, .16, c.z), colour * .7, .8, .04)
    old.paint = paint
def one_shoe(m, below=3.05):
    """A sandal on his right foot. The other one was lost on the way, and he has not noticed it yet."""
    sandals(m, below=below); shod, bare_ = m.part('foot'), None; shod.places = shod.places[1:]; m.add('foot2', shod.net, W_FOOT, lambda c: mob.bare_toes(m, c), both=True, flat=1.5, point=False).places.pop()
def ankles(m, paint, below=3.05):
    """What one sees above a low shoe when he lifts the foot: the legs of who is in sandals, in something else."""
    first = len(m.parts); mob.sandals(m, below=below); m.parts = [p for p in m.parts[:first]] + [p for p in m.parts[first:] if p.name == 'shin']; m.part('shin').paint = paint
def suede_boots(m, colour=rgb(228, 214, 184)):
    """Boots of pale suede."""
    look = m.look; m.look = {**look, 'leather': colour}; first = len(m.parts); m.boots(length=.92, wide=.90, laced=False); m.look = look; m.parts = m.parts[:first] + [p for p in m.parts[first:] if p.name == 'shaft']; with_look(m, m.part('shaft'), leather=colour); mob.street_shoes(m, colour, sole=rgb(84, 68, 52), lace=rgb(140, 116, 80), dirt=.3, size=1.07)
def trainers(m, colour=rgb(224, 214, 194), stripe=rgb(52, 62, 84)):
    """White ones, as far as the road has left them white, with a dark stripe and no name."""
    ankles(m, lambda c: (c.lay(c.all, rgb(214, 204, 184), .95), setattr(c, 'H', c.H + .018 * np.sin(c.v * 2 * np.pi * 20))))
    mob.street_shoes(m, colour, sole=rgb(204, 176, 132), lace=rgb(240, 234, 220), cap=rgb(206, 196, 172), dirt=.5, size=1.07); repaint(m.part('foot'), lambda c: [c.lay(.9 * band(q - .05, q + .05, c.x - .55 * (c.z - .6), .015) * step(.34, .38, c.z) * (1 - step(.30, .36, .9 - np.abs(c.y - .78 - .087 * np.maximum(c.x, 0)) * 1.6)), stripe, .7) for q in (.16, .42)])
def socks_in_sandals(m, below=3.05):
    """White socks in his sandals. His mother insists."""
    mob.sandals(m, below=below); knit = rgb(232, 224, 206); leather = rgb(112, 74, 44)
    def sock(c):
        c.lay(c.all, knit, .95); c.H += .012 * np.sin(c.t * 40); x, top = c.x - .16, step(.12, .2, c.z); q = x + .2 * (c.y - .8); seam(c, q - 1.34, .05, .03, .14); ahead = band(.60, 1.06, q, .02) * top; heel = band(.48, .74, c.z + .30 * x, .02) * step(.45, .3, x); c.lay(np.maximum(ahead, heel), leather, .8, .07); c.lay(1 - step(.10, .13, c.z), leather * .7, .9, .03)
    m.part('foot').paint = sock; m.part('shin').paint = lambda c: (c.lay(c.all, knit, .95), setattr(c, 'H', c.H + .018 * np.sin(c.v * 2 * np.pi * 22)), folds(c, c.p.lu * .6, .5, 4, .05, .11, 1.1, (-.25, .25), seed=6), [c.lay(band(q - .06, q + .06, c.z, .012), rgb(64, 74, 96), .9) for q in (2.66, 2.44)])

# ---------------------------------------------------------------- what only some have on them
def sunglasses(m): suits.sunglasses(m, lens=rgb(30, 32, 38), frame=rgb(40, 36, 34))
def shoulder_bag(m, colour=rgb(150, 128, 84)):
    """A bag on a long strap over the left shoulder, behind his right hip, where no knee comes up against it."""
    look = m.look; m.look = {**look, 'vest': colour}; m.pouch('bag', (-1.25, -1.15, 8.25), 1.55, 1.45, .62, colour=colour, edge=.16, rows=1, cols=1, sink=.25, bulge=.10); m.look = look; way = [(-1.20, 8.55), (-.80, 9.35), (-.20, 10.15), (.42, 10.95), (.82, 11.85)]; m.over_chest('strap', way, .30, lambda c: (c.lay(c.all, colour * .62, .85), [seam(c, c.t - q, .02, .015, .10) for q in (.08, .32)]), back_=way, thick=.13)
def welders_mask(m, name='visor'):
    """A cloth bound over his head, and on it a welder's mask pushed up, painted in the army's colour: what flies about here is no sparks, but one never knows."""
    tied_behind(m); a = np.radians(np.linspace(-78, 78, 9)); R = []; C = V(-.14, 0, 13.60); Q = about('y', -70)
    for z, f, w in ((-1.02, .70, .50), (-.98, .84, .62), (-.55, 1.16, .92), (.10, 1.22, 1.00), (.58, 1.14, .96), (.80, .92, .80), (.80, .78, .66)): R.append(np.stack([f * np.cos(a), w * np.sin(a), np.full(9, z + .10 * (z > .5)) - .12 * np.abs(np.sin(a)) ** 3 * (z > 0)], 1) @ Q.T + C)
    def shell(c): L = (c.P - C) @ Q; y, z = L[..., 1], L[..., 2]; c.lay(c.all, ARMY * .97, .5, team=True); light(c, .12); seam(c, edge_of(c) - .10, .03, .02, .12); q = np.maximum(np.abs(y) - .44, np.abs(z - .14) - .20) + 9 * (L[..., 0] < .4); c.lay(1 - step(.07, .09, q), rgb(58, 56, 56), .6, .04); on = 1 - step(-.01, .01, q); c.lay(on, rgb(24, 42, 34), .15, -.03); c.glow += (on * band(.02, .10, z - .14 - .2 * y, .03) * .35)[..., None] * V(.7, 1, .8)
    m.add(name, np.array(R), HEAD, shell, loop=False, fine=1.2, inside=tuple(C))
    for s, tag in ((1, ''), (-1, '2')): m.add(name + '-knob' + tag, turned([(-.10, .20), (.06, .20), (.09, .15), (.09, 0)], 8, (-.02, s * 1.02, 13.72), about('z', 90 * s)), HEAD, plain(rgb(66, 62, 60), .6), fine=.6, **({} if s > 0 else {'like': name + '-knob'}))
def beads_on_rifle(m, colour=rgb(66, 130, 120), other=rgb(214, 170, 70)):
    """A string of beads wound round the stock of his rifle."""
    part = m.part('stock'); P = part.at(np.linspace(0, 1, 60), np.linspace(0, 1, 60)).reshape(-1, 3); x0, x1 = P[:, 0].min(), P[:, 0].max(); x = x0 + .62 * (x1 - x0); near_ = P[np.abs(P[:, 0] - x) < .15]; z0, z1, y1 = near_[:, 2].min(), near_[:, 2].max(), np.abs(near_[:, 1]).max(); mid = V(x, 0, (z0 + z1) / 2); a = np.arange(14) * 2 * np.pi / 14
    def string(c): s = c.v * 28; c.lay(c.all, np.where((np.floor(s) % 5 == 0)[..., None], other, colour), .4); c.col = c.col * (1 - .6 * step(.72, 1, np.abs(s % 1 - .5) * 2))[..., None]; c.H += .03 * (1 - (np.abs(s % 1 - .5) * 2) ** 2)
    for i, lean in enumerate((.10, -.16)): W = np.stack([lean * np.sin(a) + .05 * i, np.cos(a) * (y1 + .05), np.sin(a) * ((z1 - z0) / 2 + .05)], 1) + mid; out = unit((W - mid) * V(0, 1, 1)); m.add(f'rifle-beads{i}', np.array([W - out * .03 + V(-.055, 0, 0), W + out * .05, W - out * .03 + V(.055, 0, 0)]), solid('weapon'), string, space='weapon', fine=1.1, inside=tuple(mid), **({} if not i else {'like': 'rifle-beads0'}))
