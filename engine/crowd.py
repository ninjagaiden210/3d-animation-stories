# Background people: dressed sources (painted clothes, coat, hat), action from capture or a computed step, and light copies by instance.
import bpy, math, sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base as B, body as CO, materials as MT, mesh as M, recorder as G, cast as EL
from body import HAND
from mathutils import Vector
from mathutils.bvhtree import BVHTree
nape = lambda v: .030 * B.sm(.0, .115, v[:, 1]) * (v[:, 2] < .03)  # how much the brim of the flat cap drops at the back
def hat(kind, color, ID):
    m = MT.simples('felt_' + ID, color, .92, vary=.12); ribbon = MT.simples('ribbon_' + ID, '#17120e', .6); a = np.linspace(0, 2 * math.pi, 48, endpoint=False)
    if kind == 'fedora':
        pf = [(.0, .118), (.045, .122), (.078, .112), (.092, .085), (.099, .04), (.103, .012), (.106, .002), (.125, .000), (.150, .004), (.166, .012), (.168, .010), (.150, .000), (.104, -.004)]; o = M.lathe('hat', pf, m, 48); M.apply(o, lambda v: np.c_[v[:, 0] * (.86 + .02 * (v[:, 2] < .02)), v[:, 1] * 1.06, v[:, 2] - .030 * np.exp(-(v[:, 0] / .022) ** 2) * (v[:, 2] > .09) + .010 * (abs(v[:, 0]) / .15) ** 2 * (v[:, 2] < .02)]); f = M.lathe('ribbon', [(.1035, .004), (.1055, .006), (.1035, .034), (.1005, .036)], ribbon, 48); M.apply(f, lambda v: v * np.array([.875, 1.065, 1])); return [o, f]
    if kind == 'flat_cap':
        pf = [(0, .098), (.06, .096), (.104, .080), (.126, .048), (.116, .018), (.104, .000), (.101, -.012)]; o = M.lathe('flat_cap', pf, m, 48); M.apply(o, lambda v: np.c_[v[:, 0] * .96, v[:, 1] * 1.18 - .018 * (v[:, 2] > .01), v[:, 2] + .16 * np.minimum(v[:, 1], 0) * (v[:, 2] > .01) * .9 + .004 * (v[:, 2] > .01) * np.sin(np.arctan2(v[:, 1], v[:, 0]) * 8) - nape(v)]); fo = M.lathe('lining', [(0, .012), (.05, .008), (.088, .000), (.1015, -.008)], m, 48); M.apply(fo, lambda v: np.c_[v[:, 0] * .96, v[:, 1] * 1.18 - .004, v[:, 2] - nape(v)]); u, w = np.meshgrid(np.linspace(-1, 1, 21), np.linspace(0, 1, 6), indexing='ij'); g = u * 1.05; P = np.stack([np.sin(g) * (.096 + .008 * w), -np.cos(g) * (.112 + .055 * w * np.cos(g)), .004 - .016 * w - .010 * u ** 2 * w], -1); p = M.grade('visor', P, m); s = p.modifiers.new('e', 'SOLIDIFY'); s.thickness = .004; return [o, p, fo]
    if kind == 'cloche': pf = [(0, .125), (.05, .122), (.086, .100), (.102, .06), (.106, .01), (.110, -.03), (.122, -.055), (.128, -.066), (.122, -.064), (.104, -.03)]; o = M.lathe('cloche', pf, m, 48); M.apply(o, lambda v: np.c_[v[:, 0] * .90, v[:, 1] * 1.06, v[:, 2] - .012 * (v[:, 1] < 0) * (v[:, 2] < 0)]); f = M.lathe('ribbon', [(.105, .004), (.1085, .006), (.1065, .034), (.103, .036)], ribbon, 48); M.apply(f, lambda v: v * np.array([.905, 1.07, 1])); return [o, f]
    if kind == 'military':  # campaign hat, straight brim
        pf = [(0, .128), (.035, .127), (.062, .118), (.084, .088), (.097, .04), (.101, .010), (.104, .002), (.165, .004), (.172, .002), (.165, -.001), (.100, -.004)]; o = M.lathe('campaign', pf, m, 48); M.apply(o, lambda v: np.c_[v[:, 0] * .90, v[:, 1] * 1.04, v[:, 2] - .02 * (v[:, 2] > .08) * abs(np.sin(2 * np.arctan2(v[:, 1], v[:, 0])))]); return [o]
    if kind == 'helmet': return [M.lathe('cloth', [(0, .105), (.05, .10), (.09, .075), (.105, .03), (.107, -.02)], m, 40)]
    return []
def coat(arm, body, ID, color, low=.50, high=1.45, slack=.016, turned=.07, opening=True):
    W = body.matrix_world; D = body.data; b = BVHTree.FromPolygons([W @ v.co for v in D.vertices], [tuple(p.vertices) for p in D.polygons]); nz_, na = 30, 56; zs = np.linspace(low, high, nz_); an = np.linspace(0, 2 * math.pi, na, endpoint=False); R = np.zeros((nz_, na))
    for i, z in enumerate(zs):
        cy = .01
        for j, a in enumerate(an):
            d = Vector((math.sin(a), -math.cos(a), 0)); lim = min(.27, (.205 if z > 1.12 else .30) / max(abs(d.x), 1e-3)); r = .07; p = Vector((0, cy, z)); q0 = 0
            for _ in range(8):
                q = b.ray_cast(p + d * q0, d, lim - q0)
                if q[0] is None: break
                q0 = (q[0] - p).length + 1e-4; r = max(r, min(q0, lim))
            R[i, j] = r
    base = np.array([.155 / math.sqrt((math.sin(a) * .95) ** 2 + (math.cos(a) * 1.35) ** 2) for a in an]); skirt = np.clip((1.0 - zs) / .5, 0, 1)[:, None]; R = np.maximum(R, base * np.clip((1.05 - zs) / .1, 0, 1)[:, None]); R = np.where(zs[:, None] < .92, np.maximum(R, R[np.argmin(abs(zs - .92))][None] * .98), R)
    for _ in range(3): R = np.maximum(R, (np.roll(R, 1, 1) + R + np.roll(R, -1, 1)) / 3); Q = R.copy(); Q[1:-1] = np.maximum(R[1:-1], (R[:-2] + R[1:-1] + R[2:]) / 3); R = Q
    R = R + (slack + .004) * (1 - B.sm(1.18, 1.43, zs))[:, None] - .004 + turned * skirt ** 1.3 * (1 + .22 * np.sin(an * 7 + .7) * skirt); P = np.stack([R * np.sin(an), .01 - R * np.cos(an), np.repeat(zs[:, None], na, 1)], -1); m = MT.simples('la_' + ID, color, .95, vary=.14, esc=90); slot = np.interp(zs, [low, .95, 1.08, 1.45], [.012, .010, .012, .085]) if opening else 0 * zs; xm = (P[:-1, :, 0] + P[1:, :, 0]) / 2; front = np.cos(an + math.pi / na)[None] > 0
    if opening:  # open front: the middle column becomes a V collar
        for side_, j in ((1, 1), (-1, na - 1)): P[:, j, 0] = side_ * np.maximum(slot, .004); P[:, j, 1] = P[:, 0, 1] - .006 + .4 * np.maximum(slot - .02, 0)
        P[:, 0, 1] += .03
    msc = np.ones((nz_ - 1, na), bool); msc[zs[:-1] > 1.06, 0] = msc[zs[:-1] > 1.06, na - 1] = not opening; o = M.grade(ID + '_coat', P, m, close_up=True, mask=msc); o.data.materials.append(MT.simples('crack_' + ID, '#0d0a08', .95))
    for q in o.data.polygons:
        if opening and abs(q.center.x) < .012 and q.center.y < 0: q.material_index = 1; EL.copy_of_weights(body, o); vg = o.vertex_groups
    for v in o.data.vertices:  # skirt: half left thigh, half right thigh, hips at the top
        if v.co.z < .96:
            for g in list(v.groups): vg[g.group].remove([v.index])
            k = min(1, max(0, (v.co.z - .60) / .36)); l = float(B.sm(-.13, .13, v.co.x)); vg['Bip01 Pelvis'].add([v.index], .15 + .85 * k, 'REPLACE'); vg['Bip01 L Thigh'].add([v.index], .85 * (1 - k) * l, 'REPLACE'); vg['Bip01 R Thigh'].add([v.index], .85 * (1 - k) * (1 - l), 'REPLACE')
    me = o.data; me.transform(arm.matrix_world.inverted()); o.parent = arm; k = o.modifiers.new('a', 'ARMATURE'); k.object = arm; s = o.modifiers.new('e', 'SOLIDIFY'); s.thickness = .8; s.offset = 0; return o
def dress(name, F, TX):  # dressed background character, without strands
    A = EL.load_now(F['body'], 0); arm, body = A['arm'], A['mesh']; ID = name.upper(); T = lambda s: f'{TX}/{name}_{s}.png'; cab = None
    if F.get('head', F['body']) != F['body']:
        C = EL.load_now(F['head'], 0); cab = C['mesh']; bpy.context.view_layer.update(); next(m for m in cab.modifiers if m.type == 'ARMATURE').object = arm; Mw = cab.matrix_world.copy(); cab.parent = arm; cab.matrix_world = Mw; bpy.data.objects.remove(C['arm']); EL.so(body, 'body'); strip_off(cab, 'body'); EL.skin(next(m for m in cab.data.materials if 'head' in m.name), EL.tx(F['head'], 'head_color'), None, .1); cab.name = ID + '_cab'
    mb = next(m for m in body.data.materials if 'body' in m.name); EL.skin(mb, T('body'), EL.tx(F['body'], 'body_normal'), 0, .88); arm.name = ID; body.name = ID + '_body'; o_cab = cab or body; W = o_cab.matrix_world; top = max((W @ v.co).z for v in o_cab.data.vertices)
    for ob in [o for o in (body, cab) if o]:
        if ob.data.shape_keys: ob.shape_key_clear()
    ex = []
    if F.get('hat'):
        base_ = top - F.get('sinks', {'flat_cap': .088, 'cloche': .030}.get(F['hat'][0], .072)); hs = hat(F['hat'][0], F['hat'][1], ID)
        for o in hs: o.data.transform(__import__('mathutils').Matrix.Translation((0, -.012, top - F.get('sinks', {'flat_cap': .088, 'cloche': .030}.get(F['hat'][0], .072)))) @ __import__('mathutils').Matrix.Rotation(math.radians(F.get('lean', 5)), 4, 'X'))
        print(name, 'hair tucked in:', settle(o_cab, hs[:1], base_, {'cloche': .044, 'flat_cap': .034}.get(F['hat'][0], .004), .082 if F['hat'][0] == 'cloche' else 0))
        for o in hs:
            g = o.vertex_groups.new(name='Bip01 Head'); g.add(range(len(o.data.vertices)), 1, 'REPLACE'); o.data.transform(arm.matrix_world.inverted()); o.parent = arm; o.name = ID + '_' + o.name.split('.')[0]; k = o.modifiers.new('a', 'ARMATURE'); k.object = arm
            for i in range(len(o.modifiers)):
                if o.modifiers[i].type == 'SOLIDIFY': o.modifiers[i].thickness = .4
    if F.get('coat'): coat(arm, body, ID, **F['coat']); tuck(arm, body, F['coat'].get('low', .5))
    if F.get('suspenders'): EL.ribbons(arm, body, ID, F['suspenders'])
    return arm
def settle(cab, hats, base, down=.004, bun=0.):  # hair and scalp above the brim shrink to fit inside the hat (which is still in world space)
    V, P = [], []
    for o in hats: k = len(V); V += [v.co.copy() for v in o.data.vertices]; P += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    b = BVHTree.FromPolygons(V, P); W = cab.matrix_world; Wi = W.inverted(); n = 0
    for v in cab.data.vertices:
        p = W @ v.co
        if p.z < base - down - bun: continue
        if p.z < base - down:  # right below the brim the bun sinks gradually, without a step
            c = Vector((0, -.012, p.z)); d = p - c; L = d.length; k = float(B.sm(.026, bun, base - down - p.z))
            if p.y > .02 and L > .098: v.co = Wi @ (c + d / L * (.098 * (1 - k) + L * k)); n += 1
            continue
        c = Vector((0, -.012, min(p.z, base + .030))); d = p - c; L = d.length
        if L < 1e-4: continue
        q = b.ray_cast(c, d / L, .25)
        fo = .008 + .022 * float(B.sm(base + .004, base + .035, p.z))  # at the top of the head there is more slack: no strand goes through the cloth
        if q[0] is not None and L > q[3] - fo: v.co = Wi @ (c + d / L * max(.01, q[3] - fo)); n += 1
    return n
def tuck(arm, body, low, amount=.020):  # the trunk shrinks under the coat, except at the front opening
    G_ = {g.index: g.name for g in body.vertex_groups}; W = body.matrix_world; Wi = W.inverted(); R = W.to_3x3()
    for v in body.data.vertices:
        p = W @ v.co
        if not low + .02 < p.z < 1.46: continue
        tr = sum(g.weight for g in v.groups if any(k in G_[g.group] for k in ('Pelvis', 'Spine', 'Clavicle'))); so = sum(g.weight for g in v.groups) or 1; open_up = (1 - B.sm(.045, .10, abs(p.x))) * (p.y < 0) * B.sm(1.00, 1.08, p.z); k = amount * float(tr / so) * (1 - float(open_up)) * (1 - float(B.sm(1.24, 1.33, p.z)))
        if k > 1e-4: v.co = Wi @ (p - (R @ v.normal).normalized() * k)
def strip_off(obj, part):
    import bmesh; me = obj.data; k = [i for i, m in enumerate(me.materials) if part in m.name]; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index in k], context='FACES'); b.to_mesh(me); b.free()
def step(t, vel=1.15, per=1.08, phase=0., seed=0, weight=1.):  # walking in place: the object is what moves at vel m/s in direction -Y
    n = len(t); c = CO.Body(t, 'm_idle_neutral_01', 3. + seed * 1.7); c.calms(['Pelvis', 'Spine', 'L Thigh', 'R Thigh', 'L Calf', 'R Calf', 'L Foot', 'R Foot'], 1.); f = (t / per + phase) * 2 * math.pi; j = 1 + .06 * B.noise(t, .3, seed + 3); bob = -.022 - .017 * np.cos(2 * f + .4); c.root(np.stack([.018 * np.sin(f), 0 * t, bob], -1), (1, 0, 0, 0)); c.add_on('Pelvis', yaw=6 * np.cos(f), roll=-3.2 * np.sin(f)); c.add_on('Spine', pitch=-3 * weight, yaw=-5 * np.cos(f), roll=1.6 * np.sin(f)); c.add_on('Spine2', yaw=-7 * np.cos(f), pitch=1.2 * np.cos(2 * f)); c.add_on('Neck', yaw=5 * np.cos(f)); c.add_on('Head', yaw=9 * B.noise(t, .16, seed + 9), pitch=3 * B.noise(t, .2, seed + 5) - 1.2 * np.cos(2 * f))
    for l, s in (('L', 1), ('R', -1)): b = s * np.cos(f - .25); c.add_on(f'{l} UpperArm', pitch=20 * b * j); c.add_on(f'{l} Forearm', pitch=9 * b - 13)
    c.fk(); S_ = vel * per
    for l, s, d in (('L', 1, 0.), ('R', -1, .5)):
        u = (t / per + phase + d + .25) % 1; ap = .60; w = np.clip((u - ap) / (1 - ap), 0, 1); e = w * w * (3 - 2 * w); y = np.where(u < ap, -.5 * ap + u, .5 * ap - ap * e) * S_; z = .098 + .105 * np.sin(math.pi * w) ** 1.2 * np.where(u < ap, 0, 1) + .055 * B.sm(ap - .14, ap, u) * (1 - B.sm(ap, ap + .25, u)) + .02 * (1 - B.sm(0, .08, u)); an = 24 * B.sm(ap - .16, ap, u) * (1 - B.sm(ap + .05, ap + .28, u)) - 17 * (B.sm(.86, 1, u) + (1 - B.sm(0, .09, u))); q = B.qa((1, 0, 0), np.radians(an)); c.foot(l, np.stack([np.full(n, s * .085), y + .035, z], -1), 1., (s * .06, -1, 0), B.qm(q, np.broadcast_to(CO.REP_R[CO.I[f'{l} Foot']], (n, 4))))
    for l in 'LR': c.fingers(l, CO.HAND['released'], .8)
    return c
def action(t, name, seed=0, vel=1.):
    if name == 'anda': return step(t, 1.15 * vel, 1.08 / (vel ** .5), seed * .37 % 1, seed)
    if name == 'hurry': return step(t, 1.75, .86, seed * .37 % 1, seed, 2.2)
    if name == 'receive':  # reaches out, grabs and brings it close; seed = second of the grab
        k = B.spring(B.keyed(t, (seed - .7, 0), (seed, 1), (seed + .3, 1), (seed + 1.2, .25)), 3.5, .8); c = CO.Body(t, 'm_idle_neutral_01', 2.); c.add_on('Spine', pitch=-7 * k); c.add_on('Head', pitch=-6 * k); c.fk(); c.hand('R', np.stack([-.16 + 0 * t, -.26 - .30 * k, 1.12 + .10 * k], -1), 1., (-1, .3, -.8), c.palm('R', (.1, -1, .1), (.25, 0, 1))); c.fingers('R', {a: (v[0] * .5, v[1]) for a, v in CO.HAND['claw'].items()}); return c
    if name == 'juggle':  # three balls in a cascade; the balls come from balls_in_air(t)
        c = CO.Body(t, 'm_idle_neutral_01', 1.); c.add_on('Spine', pitch=-4); c.add_on('Neck', pitch=9); c.add_on('Head', pitch=8 + 2 * np.sin(2 * math.pi * t * 2), yaw=3 * np.sin(2 * math.pi * t)); c.fk()
        for l, s in (('L', 1), ('R', -1)): f = 2 * math.pi * (t / .5 + (0 if l == 'L' else .5)); c.hand(l, np.stack([s * (.215 + .055 * np.cos(f)), -.34 + 0 * t, 1.07 + .060 * np.sin(f)], -1), 1., (s * .5, .5, -.8), c.palm(l, (-s * .25, -1, .10), (0, 0, 1))); c.fingers(l, HAND['released'])
        return c
    c = CO.Body(t, {'speech': 'm_gestic_talk_excited_01', 'drink': 'm_drink_drinking', 'point_at': 'm_gestic_presentation_right_01', 'wave_hand': 'm_wave_01', 'nervous': 'm_idle_nervous_01', 'stop': 'm_idle_neutral_01', 'run_fast': 'm_run_fast_01'}[name], seed * 1.93 % 7, .92 + .16 * ((seed * .618) % 1), seam=0 if name == 'run_fast' else .6); r = 1. if name != 'run_fast' else 0.; c.add_on('Neck', yaw=9 * r * B.noise(t, .13, seed + 2)); c.add_on('Head', yaw=10 * r * B.noise(t, .17, seed + 21), pitch=4 * r * B.noise(t, .15, seed + 11)); return c.fk()
def balls_in_air(t, i):  # position of ball i (0..2) in the space of the juggler
    u = (t / 1.5 + i / 3) % 1; k = u >= .5; v = np.clip((u % .5) / .5 / .86, 0, 1); side = np.where(k, -1, 1); return np.stack([side * (.17 - .42 * v), np.full(len(t), -.42), 1.13 + .74 * 4 * v * (1 - v)], -1)
_c = []
def mug():
    if not _c or _c[0].name not in bpy.data.meshes: o = M.lathe('mug', [(0, .004), (.034, .004), (.037, 0), (.038, .085), (.034, .085), (.032, .01), (0, .01)], MT.simples('agata', '#d9dcd8', .3), 18); M.apply(o, lambda v: v - np.array([0, 0, .042])); _c[:] = [o.data]; return o
    o = bpy.data.objects.new('mug', _c[0]); bpy.context.scene.collection.objects.link(o); return o
def sources(path, t, items):
    """items: [(character, action, seed)]. Returns collections outside the scene, ready to instance."""
    with bpy.data.libraries.load(os.path.abspath(path)) as (since, stop): stop.objects = list(since.objects)
    base = {}
    for o in stop.objects: base.setdefault(o.name.split('_')[0].split('.')[0], []).append(o)
    R = []
    for name, ac, seed in items:
        col = bpy.data.collections.new(f'{name}_{ac}_{seed}'); obs = base[name.upper()]; mapping = {}
        for o in obs: k = o.copy(); mapping[o] = k; col.objects.link(k)
        for o, k in mapping.items():
            if o.parent in mapping: k.parent = mapping[o.parent]; k.matrix_parent_inverse = o.matrix_parent_inverse
            for md in k.modifiers:
                if md.type == 'ARMATURE': md.object = mapping.get(md.object, md.object)
        arm = next(k for o, k in mapping.items() if o.type == 'ARMATURE'); arm.animation_data_clear(); lug = bpy.data.objects.new('lug', None); col.objects.link(lug); mw = arm.matrix_basis.copy(); arm.parent = lug; arm.matrix_basis = mw; ca = action(t, ac, seed); G.body(arm, ca, lug); col['action'] = ac; col['phase'] = seed * .37 % 1
        if ac == 'receive': col['hand'] = (ca.P[:, CO.I['R Hand']] + B.qv(ca.R[:, CO.I['R Hand']], np.broadcast_to(CO.OF[CO.I['R Finger2']], (len(t), 3))) * 1.15).ravel().tolist()
        if ac == 'drink': cn = mug(); col.objects.link(cn); bpy.context.scene.collection.objects.unlink(cn); mp = ca.P[:, CO.I['R Hand']]; mq = ca.R[:, CO.I['R Hand']]; ex = B.qv(mq, np.broadcast_to(CO.OF[CO.I['R Finger2']], (len(t), 3))); cn.rotation_mode = 'QUATERNION'; pol = B.qv(mq, np.broadcast_to(CO.OF[CO.I['R Finger0']], (len(t), 3))); up = B.nz(pol - (pol * B.nz(ex)).sum(-1, keepdims=True) * B.nz(ex)); G.record(cn, 'location', mp + ex * 1.05 + up * .01 - B.nz(np.cross(ex, up)) * .035); G.record(cn, 'rotation_quaternion', B.continuous(B.m2q(B.base(B.nz(ex), up)[..., [0, 2, 1]] * np.array([1, -1, 1]))))
        R.append(col)
    return R
def copy_of(col, pos, turn=0., esc=1., name='person'):
    o = bpy.data.objects.new(name, None); o.instance_type = 'COLLECTION'; o.instance_collection = col; bpy.context.scene.collection.objects.link(o); o.location = pos; o.rotation_euler = (0, 0, turn); o.scale = (esc,) * 3; return o
if __name__ == '__main__':  # builds and saves them all: -- <cast.json> <tex> <output.blend>
    a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); E = json.load(open(a[0], encoding='utf-8'))
    for n, F in E.items(): dress(n, F, a[1]); print('DRESSED', n, flush=True)
    __import__('store').store(a[2]); print('SAVED')
