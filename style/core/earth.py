"""Cut earth: an upright cut with holes (shaft, tunnels, pocket), rising water, rain and the land on top.
World in meters: x to the right, z up, z = 0 at the ground; the camera is on the -y side and the cut is the plane y = 0."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G

# colors of the layers, from top to bottom: ground, clay, light rock, deep rock, stain
SOLOS = {
    'outback': dict(ground=('#7a3517', '#a9552a'), clay=('#7d3a1c', '#b0683a'), pale=('#8f6a49', '#c39a6c'), deepest=('#4a3a32', '#92745c'), stain='#8a4a25', bush='#a08a4a', green=.0),
    'field': dict(ground=('#3a2c1a', '#5b4a2c'), clay=('#533526', '#7d5540'), pale=('#6b533a', '#a38a63'), deepest=('#3f3a34', '#857a6c'), stain='#8a6a48', bush='#6f7a3a', green=.75),
    'snow': dict(ground=('#b9c4cc', '#e6edf2'), clay=('#4a4038', '#6f6256'), pale=('#5a5650', '#8f8a80'), deepest=('#35363a', '#6e6f74'), stain='#5b564e', bush='#8a8470', green=0.)}

def strata(soil='outback', name='strata', gold=0., dark=.80, bottom=-16.):
    """material of the cut and the walls. gold = how much the quartz vein with gold shines in the deep rock"""
    p_ = SOLOS[soil]; m, N, b = MT.new(name); p = N.pos(); s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); X, Y, Z = s.outputs
    w = N.noise(p, .55, 5, .6); w2 = N.noise(p, 2.6, 5, .62); grain = N.noise(p, 26, 5, .7); stain = N.noise(p, 1.3, 6, .65, .5); thin = N.noise(N.scale(p, (1, 1, 7)), 1.7, 6, .65)
    z = N.m('ADD', Z, N.m('ADD', N.m('MULTIPLY', N.m('SUBTRACT', w, .5), 1.5), N.m('MULTIPLY', N.m('SUBTRACT', w2, .5), .35)))
    def line(v, l): f = N.m('FRACT', v); return N.ramp(N.m('MINIMUM', f, N.m('SUBTRACT', 1., f)), 0, l, 1, 0)
    def color(par, a=.6): return N.mix(N.m('ADD', N.m('MULTIPLY', thin, a), N.m('MULTIPLY', stain, 1 - a)), *par)
    # deep rock: tilted blocks with cracks
    dn = N.new('TexNoise'); N.L(p, dn.inputs['Vector']); dn.inputs['Scale'].default_value = 1.7; dn.inputs['Detail'].default_value = 5; ds = N.new('VectorMath', operation='MULTIPLY_ADD'); N.L(dn.outputs[1], ds.inputs[0]); ds.inputs[1].default_value = (.9, .9, .9); N.L(p, ds.inputs[2])
    q = N.new('Mapping'); N.L(ds.outputs[0], q.inputs[0]); q.inputs['Rotation'].default_value = (0, math.radians(24), 0); q.inputs['Scale'].default_value = (.55, .55, 1.7)
    f1 = N.ramp(N.voronoi(q.outputs[0], 1.0, 'DISTANCE_TO_EDGE'), 0, .035, 1, 0); f2 = N.ramp(N.voronoi(q.outputs[0], 3.1, 'DISTANCE_TO_EDGE'), 0, .05, 1, 0); tone = N.new('SeparateColor'); N.L(N.voronoi(q.outputs[0], 1.0, 'F1', 'Color'), tone.inputs[0])
    fen = N.m('MAXIMUM', N.m('MULTIPLY', f1, N.ramp(w2, .36, .56, .15, 1.)), N.m('MULTIPLY', f2, N.ramp(stain, .46, .62, 0., .55))); fun = N.mix(N.m('ADD', N.m('MULTIPLY', thin, .5), N.m('MULTIPLY', tone.outputs[0], .5)), *p_['deepest']); fun = N.mix(N.m('MULTIPLY', fen, .7), fun, '#1b1512')
    fun = N.mix(N.m('MULTIPLY', N.ramp(stain, .55, .75), .45), fun, p_['stain'])
    if gold:  # quartz vein running across, with specks of gold
        zz = N.new('Mapping'); N.L(p, zz.inputs[0]); zz.inputs['Rotation'].default_value = (0, math.radians(-38), 0); sz = N.new('SeparateXYZ'); N.L(zz.outputs[0], sz.inputs[0])
        v = N.m('ADD', N.m('DIVIDE', sz.outputs[2], 3.4), N.m('MULTIPLY', N.m('SUBTRACT', w2, .5), .22)); ve = line(v, .040); fun = N.mix(N.m('MULTIPLY', ve, .85), fun, '#b9ac95')
        pt = N.m('MULTIPLY', N.ramp(N.noise(p, 17, 4, .7), .60, .66), ve); fun = N.mix(pt, fun, '#d79a2c'); N.L(N.m('MULTIPLY', pt, .9), b.inputs['Metallic'])
    cla = N.mix(N.m('MULTIPLY', line(N.m('ADD', N.m('DIVIDE', Z, .42), N.m('MULTIPLY', w2, 1.1)), .10), .55), color(p_['pale']), p_['stain'])
    # clay with cobbles
    vo = N.new('TexVoronoi'); vo.inputs['Scale'].default_value = 2.6; N.L(N.scale(p, (1, 1, 1.4)), vo.inputs['Vector']); sc = N.new('SeparateColor'); N.L(vo.outputs['Color'], sc.inputs[0])
    sx = N.m('MULTIPLY', N.m('SUBTRACT', N.m('MULTIPLY', N.m('POWER', sc.outputs[0], 3.), .32), vo.outputs['Distance']), 30, hold=True); bar = N.mix(sx, color(p_['clay'], .3), p_['pale'][1])
    t1, t2, t3 = N.ramp(z, -7.6, -7.1), N.ramp(z, -3.2, -2.9), N.ramp(z, -.62, -.40)
    c = N.mix(t3, N.mix(t2, N.mix(t1, fun, cla), bar), color(p_['ground'], .3)); c = N.mix(N.m('MULTIPLY', N.ramp(grain, .60, .30), .5), c, '#1a120c')
    c = N.mix(1., c, N.mix(N.ramp(Z, bottom, -1.), (dark,) * 3, (1., 1., 1.)), 'MULTIPLY')
    c = N.mix(1., c, N.mix(N.ramp(Y, .05, 1.2), (1., 1., 1.), (.62, .60, .60)), 'MULTIPLY')  # it is darker inside the hole
    N.L(c, b.inputs['Base Color']); b.inputs['Specular IOR Level'].default_value = .3; um = N.ramp(N.noise(p, 1.9, 4, .6), .45, .62); N.L(N.m('SUBTRACT', .92, N.m('MULTIPLY', N.m('MULTIPLY', um, N.m('SUBTRACT', 1., t2)), .45)), b.inputs['Roughness'])
    h = N.m('ADD', N.m('ADD', N.m('MULTIPLY', thin, .5), N.m('MULTIPLY', grain, .4)), N.m('ADD', N.m('MULTIPLY', N.m('MULTIPLY', fen, N.m('SUBTRACT', 1., t1)), -1.), N.m('MULTIPLY', N.m('MULTIPLY', sx, N.m('MULTIPLY', t2, N.m('SUBTRACT', 1., t3))), .6)))
    N.L(N.bumps(h, .9, .06), b.inputs['Normal']); return m

def box_d(x, z, x0, x1, z0, z1, r=.35):
    """distance to a box with round corners: negative inside"""
    cx, cz, hx, hz = (x0 + x1) / 2, (z0 + z1) / 2, (x1 - x0) / 2 - r, (z1 - z0) / 2 - r; a, b = np.abs(x - cx) - hx, np.abs(z - cz) - hz
    return np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r

def empty(holes, x, z):
    """holes: [(x0, x1, z0, z1, radius)]. Returns the signed distance, with the irregular rock edge"""
    P = np.stack([x, 0 * x, z], -1); d = np.min([box_d(x, z, *b) for b in holes], 0); return d + .10 * B.fbm(P * 1.6, 4, 3) + .035 * B.fbm(P * 6, 3, 9)

def cut_at(mat, holes, x=(-9, 9), z0=-19., top=None, step=.028, depth=1.55):
    """the cut face with the holes carved inwards (y > 0). Returns (object, distance function)"""
    nx, nz = int((x[1] - x[0]) / step), int(-z0 / step); u, v = np.meshgrid(np.linspace(*x, nx), np.linspace(0, 1, nz), indexing='ij'); tp = top(u[:, 0]) if top else 0 * u[:, 0]
    Z = z0 + (tp[:, None] - z0) * v; d = empty(holes, u, Z); k = np.clip(-d / .34, 0, 1); y = depth * np.sqrt(np.maximum(1 - (1 - k) ** 2, 0)); P = np.stack([u, 0 * u, Z], -1)
    y += (.17 * B.fbm(P * np.array([1.4, 1, 1.9]) + 5, 4, 11) + .06 * B.fbm(P * 5, 3, 13)) * k; y = np.where(d > 0, .018 * B.fbm(P * 3.1, 3, 21) + .05 * np.clip(1 - d / .12, 0, 1) ** 2, y + .05)
    return M.grade('cut_at', np.stack([u, y, Z], -1), mat), lambda a, b: empty(holes, np.asarray(a, float), np.asarray(b, float))

def floor(mat, x0, x1, z, depth=1.55, seed=3, rubble=60):
    """floor of a tunnel, with pebbles"""
    u, v = np.meshgrid(np.linspace(x0, x1, int((x1 - x0) / .05)), np.linspace(-.02, depth, 34), indexing='ij'); P = np.stack([u, v, 0 * u], -1); h = z + .035 * B.fbm(P * 2.4, 3, seed) + .012 * B.fbm(P * 9, 3, seed + 2); o = M.grade('floor', np.stack([u, v, h], -1), mat)
    r = np.random.default_rng(seed); bs = [M.stone(f'foot{seed}_{i}', (1.1, .9, .7), seed * 13 + i, mat, 2, .7) for i in range(5)]
    for i in range(rubble): q = bpy.data.objects.new('foot', bs[i % 5].data); PL.S().collection.objects.link(q); s = .03 + .14 * r.random() ** 4; q.scale = (s,) * 3; q.location = (r.uniform(x0 + .1, x1 - .1), depth * r.random() ** .7, z + s * .22); q.rotation_euler = r.uniform(0, 6.28, 3)
    for q in bs: q.hide_render = True
    return o

def flooding(t, holes, level, x=(-9, 9), z=(-19, 0), depth=1.5, color=('#04242b', '#1c6f70'), pocket_ceiling=None, y=.075, denso=.62):
    """water seen in the cut: level = height per frame. pocket_ceiling = (x limit, height): left of that x the water does not go above that height.
    The front is a transparent sheet; on top goes a water mirror."""
    level = np.broadcast_to(np.asarray(level, float), t.shape); m, N, b = MT.new('water_cutface'); m.surface_render_method = 'DITHERED'; p = N.pos(); s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); X, Z = s.outputs[0], s.outputs[2]; niv, tp = N.value('LEVEL'), N.value('TIMING')
    if pocket_ceiling: k = N.m('LESS_THAN', X, pocket_ceiling[0]); lim = N.m('ADD', N.m('MULTIPLY', k, N.m('MINIMUM', niv, pocket_ceiling[1])), N.m('MULTIPLY', N.m('SUBTRACT', 1., k), niv))
    else: lim = niv
    def r4(e, vel, det=3, esc=(1, 1, 1)): n = N.new('TexNoise', noise_dimensions='4D'); N.L(N.scale(p, esc), n.inputs['Vector']); N.L(N.m('MULTIPLY', tp, vel), n.inputs['W']); n.inputs['Scale'].default_value = e; n.inputs['Detail'].default_value = det; return n.outputs[0]
    wave = N.m('MULTIPLY', N.m('SUBTRACT', r4(1.6, 1.3), .5), .16); h = N.m('SUBTRACT', N.m('ADD', lim, wave), Z)  # how far below the surface
    caus = N.m('MULTIPLY', N.ramp(N.m('ABSOLUTE', N.m('SUBTRACT', r4(1.5, .45, 4, (1, 1, .55)), .5)), 0, .075, 1, 0), N.ramp(r4(.6, .3, 2), .45, .65)); depth_ = N.m('SUBTRACT', niv, Z); bottom = N.ramp(depth_, 0, 5.); c = N.mix(bottom, color[1], color[0]); c = N.mix(N.m('MULTIPLY', caus, N.ramp(depth_, .1, 6., .42, .16)), c, '#7fd0c4'); edge = N.ramp(h, .0, .06, 1, 0)
    c = N.mix(N.m('MULTIPLY', edge, .85), c, '#b9e6dc'); N.L(c, b.inputs['Base Color']); N.L(c, b.inputs['Emission Color']); N.L(N.m('ADD', .26, N.m('MULTIPLY', edge, .45)), b.inputs['Emission Strength']); b.inputs['Roughness'].default_value = .25
    N.L(N.m('MULTIPLY', N.m('GREATER_THAN', h, 0.), N.m('ADD', denso, N.m('MULTIPLY', edge, .3))), b.inputs['Alpha'])
    o = M.obj('water', [(x[0], y, z[0]), (x[1], y, z[0]), (x[1], y, z[1]), (x[0], y, z[1])], [(0, 1, 2, 3)], m, False); o.visible_shadow = False
    G.record(m.node_tree, 'nodes["LEVEL"].outputs[0].default_value', level); G.record(m.node_tree, 'nodes["TIMING"].outputs[0].default_value', t - t[0]); return o

def bubbles(t, area, n=40, seed=5, ceiling=None):
    """bubbles that rise slowly inside the water. area = (x0, x1, z0, z1)"""
    r = np.random.default_rng(seed); m = MT.simples('bubble', '#d8fff8', .1, emi=.8); base = M.sphere('bubble', 1., 2, m); base.hide_render = True
    for i in range(n):
        o = bpy.data.objects.new('bubble', base.data); PL.S().collection.objects.link(o); s = r.uniform(.010, .032); x = r.uniform(area[0], area[1]); v = r.uniform(.25, .7); alt = area[3] - area[2]; u = (r.random() * alt + v * (t - t[0])) % alt; o.scale = (s,) * 3; f = r.uniform(0, 6)
        G.record(o, 'location', np.stack([x + .05 * np.sin(t * 3 + f), r.uniform(-.02, .012) + 0 * t, area[2] + u], -1)); o.visible_shadow = False

def gush(t, x, wid, up, low, y=.10, strength=1., seed=2, name='gush'):
    """water pouring down the shaft: sheets with streaks going down. up and low: height (a number or per frame)"""
    m, N, b = MT.new(name); m.surface_render_method = 'DITHERED'; p = N.pos(); tp = N.value('TIMING'); s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); cz, bz = N.value('UP'), N.value('LOW')
    v = N.new('CombineXYZ'); N.L(N.m('MULTIPLY', s.outputs[0], 7.), v.inputs[0]); N.L(N.m('MULTIPLY', s.outputs[1], 5.), v.inputs[1]); N.L(N.m('ADD', N.m('MULTIPLY', s.outputs[2], .75), N.m('MULTIPLY', tp, 5.2)), v.inputs[2])
    r1 = N.noise(v.outputs[0], 1.6, 5, .62, .3); uv = N.attr('brink', 'Fac'); inside = N.m('MULTIPLY', N.ramp(s.outputs[2], 0., .5), 0.); a = N.m('MULTIPLY', N.ramp(r1, .42, .66), uv); a = N.m('MULTIPLY', a, N.m('LESS_THAN', s.outputs[2], cz)); a = N.m('MULTIPLY', a, N.m('GREATER_THAN', s.outputs[2], bz))
    c = N.mix(N.ramp(r1, .46, .72), '#4f6f68', '#dfeee8'); N.L(c, b.inputs['Base Color']); N.L(c, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = .30; b.inputs['Roughness'].default_value = .2; N.L(N.m('MULTIPLY', a, .80 * strength), b.inputs['Alpha']); L = []
    zc, zb = float(np.max(up)), float(np.min(low))
    for k in range(3):
        u, w = np.meshgrid(np.linspace(-1, 1, 18), np.linspace(zc, zb, 90), indexing='ij'); lg = wid * (1 - .16 * k); o = M.grade(name, np.stack([x + u * lg / 2 + .05 * B.fbm(np.stack([u * 0 + k, w * .7, u], -1), 2, seed + k), y + .12 * k + .10 * (1 - u ** 2) * -1 + .03 * np.sin(w * 2 + k), w], -1), m)
        at = o.data.attributes.new('brink', 'FLOAT', 'POINT'); at.data.foreach_set('value', (1 - np.abs(u) ** 4).ravel().astype(np.float32)); o.visible_shadow = False; L.append(o)
    for n, q in (('TIMING', t - t[0]), ('UP', up), ('LOW', low)): G.record(m.node_tree, f'nodes["{n}"].outputs[0].default_value', np.broadcast_to(np.asarray(q, float), t.shape))
    return L

def foam(t, x, wid, z, y=.06, n=46, seed=4, enable=None):
    """splash where the stream hits the water. z = height per frame"""
    r = np.random.default_rng(seed); m = MT.simples('foam', '#e9fffb', .3, emi=.25); base = M.sphere('foam', 1., 2, m); base.hide_render = True; z = np.broadcast_to(np.asarray(z, float), t.shape); enable = np.ones(len(t), bool) if enable is None else enable
    for i in range(n):
        per = r.uniform(.45, .8); u = ((t + r.random() * per) % per); a = r.uniform(-1, 1); vx, vz = a * r.uniform(.3, 1.1), r.uniform(.9, 2.3); s = r.uniform(.012, .038); o = bpy.data.objects.new('foam', base.data); PL.S().collection.objects.link(o)
        dz = vz * u - 4.9 * u ** 2; G.record(o, 'location', np.stack([x + a * wid * .35 + vx * u, y - .10 * r.random() + 0 * t, z + dz], -1)); G.record(o, 'scale', np.stack([s * (1 - .5 * u / per)] * 3, -1)); G.ve(o, (dz > -.05) & enable)

# ---------- above the ground ----------
def bumps(x, y): x, y = np.asarray(x, float), np.asarray(y, float); return (.06 * B.fbm(np.stack([x * .35, y * .35, 0 * x], -1), 4, 2) + .02 * B.fbm(np.stack([x * 1.6, y * 1.6, 0 * x + 3], -1), 3, 6)) * B.sm(0, 1.2, y) + .02 * B.fbm(np.stack([x * 2., 0 * x, 0 * x], -1), 2, 4) + B.sm(35, 95, y) * 3.2 * (1 + .8 * B.fbm(np.stack([x * .03, y * .025, 0 * x], -1), 3, 9))

def ground(soil='outback', x=(-70, 70), y=(0., 130.), wet=0., hole=None, name='ground', alt=bumps):
    p_ = SOLOS[soil]; xs = np.concatenate([np.linspace(x[0], -12, 60)[:-1], np.linspace(-12, 12, 420), np.linspace(12, x[1], 60)[1:]]); ys = y[0] + (y[1] - y[0]) * np.linspace(0, 1, 210) ** 2.4; X, Y = np.meshgrid(xs, ys, indexing='ij'); m, N, b = MT.new(name); p = N.pos()
    g = N.noise(p, .5, 6, .62, .4); f = N.noise(p, 9, 6, .7); s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); c = N.mix(N.ramp(g, .34, .64), *p_['ground']); c = N.mix(N.m('MULTIPLY', N.ramp(f, .56, .34), .5), c, tuple(v * .35 for v in MT.lin(p_['ground'][0])[:3]))
    mt = N.m('MULTIPLY', N.ramp(N.noise(p, 1.4, 5, .7), .52, .66), .25 + .55 * p_['green']); c = N.mix(mt, c, p_['bush']); puddle = N.ramp(g, .47, .41) if wet else 0.
    if wet: c = N.mix(N.m('MULTIPLY', puddle, .75 * wet), c, tuple(v * .22 for v in MT.lin(p_['ground'][0])[:3])); N.L(N.m('SUBTRACT', .80, N.m('MULTIPLY', puddle, .74 * wet)), b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = .93
    N.L(c, b.inputs['Base Color']); b.inputs['Specular IOR Level'].default_value = .35; h = N.m('ADD', f, N.m('MULTIPLY', g, 1.5)); h = N.m('MULTIPLY', h, N.m('SUBTRACT', 1., N.m('MULTIPLY', puddle, .9))) if wet else h; N.L(N.bumps(h, .7, .03), b.inputs['Normal'])
    mask = None
    if hole is not None: cx, cy = (X[:-1, :-1] + X[1:, 1:]) / 2, (Y[:-1, :-1] + Y[1:, 1:]) / 2; mask = ~((cx > hole[0]) & (cx < hole[1]) & (cy > hole[2]) & (cy < hole[3]))
    return M.grade(name, np.stack([X, Y, alt(X, Y)], -1), m, mask=mask)

def shrub(seed=0, color='#a08a4a', h=.42):
    """round tuft of dry grass"""
    r = np.random.default_rng(seed); V, F = [], []
    for _ in range(150):
        a = r.uniform(0, 6.283); inc = r.uniform(.05, 1.25); c = r.uniform(.6, 1.) * h; d = np.array([math.cos(a), math.sin(a), 0]); w = np.array([-d[1], d[0], 0]) * .006; p0 = d * r.uniform(0, .07); q = [p0 + d * math.sin(inc) * c * u ** 1.25 + np.array([0, 0, math.cos(inc) * c * u - .10 * u * u * math.sin(inc)]) for u in (0, .55, 1.)]; k = len(V); V += [q[0] - w, q[0] + w, q[1] - w * .7, q[1] + w * .7, q[2], q[2]]; F += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 4, k + 5)]
    name = 'bush' + color; m = bpy.data.materials.get(name) or MT.simples(name, color, .85, vary=.35, esc=20); o = M.obj('shrub', V, [f for f in F], m); return o

def tree(seed=0, h=6.5, leaf='#5f6b3f', bark='#9a8672'):
    """low eucalyptus: light trunk that opens into branches and thin crowns"""
    r = np.random.default_rng(seed); md = bpy.data.materials.get('bark_e') or MT.simples('bark_e', bark, .8, vary=.4, esc=18); fo = bpy.data.materials.get('leaf' + leaf) or MT.simples('leaf' + leaf, leaf, .8, vary=.45, esc=9); V, F, V2, F2 = [], [], [], []; ns = [0]
    def bough(p, d, c, r0, nv):
        n = 6; P = [p]
        for i in range(n): d = B.nz(d + r.normal(size=3) * .20 + np.array([0, 0, .07])); P.append(P[-1] + d * c / n)
        P = np.array(P); k = 7 if nv < 2 else 4; T = B.nz(np.gradient(P, axis=0)); u = B.nz(np.cross(T, [.3, .2, 1.])); w = np.cross(T, u); rr = np.linspace(r0, r0 * .55, n + 1); a = np.linspace(0, 2 * math.pi, k, endpoint=False); X = P[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * w[:, None]); F.append(M.faces_grade(n + 1, k, True) + ns[0]); V.append(X.reshape(-1, 3)); ns[0] += (n + 1) * k
        if nv < 3:
            for i in range(3): j = r.integers(3, n + 1); bough(P[j], B.nz(d + r.normal(size=3) * .8 + np.array([0, 0, .25])), c * r.uniform(.55, .75), rr[j] * .65, nv + 1)
        else:
            for _ in range(90):
                q = P[-1] + r.normal(size=3) * np.array([.42, .42, .22]) * h / 6.5; e = B.nz(r.normal(size=3) + np.array([0, 0, -.8])); w_ = B.nz(np.cross(e, r.normal(size=3))) * .022; k_ = len(V2); V2.extend([q - w_, q + w_, q + e * .17 + w_ * .3, q + e * .17 - w_ * .3]); F2.append((k_, k_ + 1, k_ + 2, k_ + 3))
    bough(np.zeros(3), np.array([r.normal() * .15, r.normal() * .15, 1.]), h * .42, h * .022, 0); a = M.obj('trunk', np.concatenate(V), np.concatenate(F), md); b = M.obj('canopy', V2, np.array(F2), fo, False); return M.merge('tree', [a, b])

def scatter(master, points, alt=bumps, esc=(.7, 1.3), seed=1, sinks=.02):
    r = np.random.default_rng(seed); master.hide_render = True
    for x, y in points: o = bpy.data.objects.new('copy_of', master.data); PL.S().collection.objects.link(o); s = r.uniform(*esc); o.scale = (s, s, s * r.uniform(.85, 1.15)); o.location = (x, y, float(alt(x, y)) - sinks); o.rotation_euler = (0, 0, r.uniform(0, 6.28))

def wood(name='wood', color='#6b5138'):
    m = bpy.data.materials.get(name)
    if m: return m
    m, N, b = MT.new(name); p = N.scale(N.obj(), (9, 9, 1.5)); g = N.noise(p, 3, 6, .65, .8); c0 = MT.lin(color)[:3]; N.L(N.mix(N.ramp(g, .3, .7), tuple(v * .40 for v in c0), tuple(v * 1.2 for v in c0)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .82; N.L(N.bumps(g, .6, .008), b.inputs['Normal']); return m

def iron(name='iron', color='#5a4a40', rust='#7a3c1c'):
    m = bpy.data.materials.get(name)
    if m: return m
    m, N, b = MT.new(name); p = N.obj(); g = N.noise(p, 6, 6, .7); k = N.ramp(g, .42, .60); N.L(N.mix(k, color, rust), b.inputs['Base Color']); N.L(N.m('SUBTRACT', .9, N.m('MULTIPLY', k, .8)), b.inputs['Metallic']); N.L(N.m('ADD', .42, N.m('MULTIPLY', k, .4)), b.inputs['Roughness']); N.L(N.bumps(g, .4, .004), b.inputs['Normal']); return m

def mine_tower(h=6.4, wid=1.5, t=None, spin=0.):
    """wooden headframe with the cable wheel above the shaft and a zinc shed beside it"""
    md, fe = wood(), iron(); L = []; top = h
    for sy in (0, 1):
        y = .22 + sy * 1.35; L += [M.pipe('leg', [(s * wid, y, -.2), (s * .42, y, top)], .095, md, 8) for s in (-1, 1)] + [M.pipe('strut', [(2.9, y, -.2), (.45, y, top - .5)], .085, md, 8)]
        for z in (.32, .62, .92): w = wid + (.42 - wid) * z; L.append(M.box('brace', (0, y - .07, z * top), (w * 2 + .25, .07, .16), md, .012))
        for a, b in ((.04, .32), (.32, .62)): wa, wb = wid + (.42 - wid) * a, wid + (.42 - wid) * b; L.append(M.pipe('x', [(-wa, y - .05, a * top), (wb, y - .05, b * top)], .042, md, 6)); L.append(M.pipe('x', [(wa, y + .05, a * top), (-wb, y + .05, b * top)], .042, md, 6))
    L.append(M.box('table', (0, .9, top), (1.25, 1.75, .12), md, .015)); fixed = M.merge('tower', L); a = np.linspace(0, 2 * math.pi, 41); R = [M.pipe('rim', [(.56 * math.cos(q), 0, .56 * math.sin(q)) for q in a], .045, fe, 8, False)] + [M.pipe('lightning', [(0, 0, 0), (.55 * math.cos(q), 0, .55 * math.sin(q))], .022, fe, 6) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)] + [M.pipe('axis', [(0, -.3, 0), (0, .3, 0)], .06, fe, 10)]
    run = M.merge('run', R); run.location = (0, .9, top + .62); M.box('bearing', (0, .62, top + .36), (.24, .10, .62), md); M.box('bearing', (0, 1.18, top + .36), (.24, .10, .62), md); M.pipe('handle', [(-.56, .9, top + .62), (-.56 + .1, .9, 2.), (-.35, .9, -.5)], .018, fe, 6)
    if t is not None: G.record(run, 'rotation_euler', np.stack([0 * t, np.broadcast_to(np.asarray(spin, float), t.shape), 0 * t], -1))
    return fixed, run

def shed(pos=(4.6, 3.4, 0), size_of=(3.4, 2.6, 2.3), seed=1):
    """corrugated zinc shed"""
    m, N, b = MT.new('zinc'); p = N.pos(); s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); g = N.noise(p, 1.6, 6, .7); f = N.noise(N.scale(p, (4, 4, .7)), 2.2, 5, .7); c = N.mix(N.ramp(g, .42, .62), '#8d8f8a', '#7a4526'); c = N.mix(N.m('MULTIPLY', N.ramp(f, .55, .75), .5), c, '#4b3a2e'); N.L(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .5; b.inputs['Metallic'].default_value = .45
    N.L(N.bumps(N.m('SINE', N.m('MULTIPLY', N.m('ADD', s.outputs[0], s.outputs[1]), 62.)), .5, .03), b.inputs['Normal']); x, y, z = pos; a, q, h = size_of; L = [M.box('p', (x, y, z + h / 2), (a, q, h), m, .01)]; v = [(-a / 2 - .2, h - .02), (0, h + .85), (a / 2 + .2, h - .02)]
    for (x0, z0), (x1, z1) in zip(v, v[1:]): o = M.obj('ceiling', [(x + x0, y - q / 2 - .2, z + z0), (x + x1, y - q / 2 - .2, z + z1), (x + x1, y + q / 2 + .2, z + z1), (x + x0, y + q / 2 + .2, z + z0)], [(0, 1, 2, 3)], m, False); o.modifiers.new('e', 'SOLIDIFY').thickness = .04
    M.obj('gable', [(x - a / 2, y - q / 2, z + h), (x + a / 2, y - q / 2, z + h), (x, y - q / 2, z + h + .75)], [(0, 1, 2)], m, False); M.box('door', (x - a * .18, y - q / 2 - .02, z + .95), (.85, .05, 1.9), wood(), .01); w = M.box('window', (x + a * .24, y - q / 2 - .02, z + 1.35), (.6, .04, .5), MT.emitter('window', (1, .55, .2), 3.2), .0); return m

def rain(t, area, n=700, seed=9, alt=9., vel=11., wind=1.6, color='#bfe0e6', strength=.5, base=0.):
    """streaks of rain. area = (x0, x1, y0, y1). A single object that falls in a loop"""
    r = np.random.default_rng(seed); m = bpy.data.materials.get('rain')
    if not m: m, N, b = MT.new('rain'); b.inputs['Base Color'].default_value = MT.lin(color); b.inputs['Emission Color'].default_value = MT.lin(color); b.inputs['Emission Strength'].default_value = .55; m.surface_render_method = 'DITHERED'; sz = N.new('SeparateXYZ'); N.L(N.pos(), sz.inputs[0]); N.L(N.m('MULTIPLY', N.m('GREATER_THAN', sz.outputs[2], base + .02), strength), b.inputs['Alpha'])
    V, F = [], []; dx = wind / vel
    for i in range(n):
        x, y, z, c = r.uniform(*area[:2]), r.uniform(*area[2:]), r.uniform(0, alt), r.uniform(.28, .62); w = r.uniform(.0035, .0075)
        for k in (0, 1): j = len(V); zz = z + k * alt; xx = x - dx * zz; V += [(xx - w, y, zz), (xx + w, y, zz), (xx + w - dx * c, y, zz + c), (xx - w - dx * c, y, zz + c)]; F.append((j, j + 1, j + 2, j + 3))
    o = M.obj('rain', V, np.array(F), m, False); o.visible_shadow = False; u = ((t - t[0]) * vel) % alt; G.record(o, 'location', np.stack([dx * u, 0 * t, base - u], -1)); return o

def drips_no_ground(t, area, n=160, seed=3, alt=bumps):
    """little crowns where the rain hits"""
    r = np.random.default_rng(seed); m = MT.simples('crown', '#d5eef0', .2, emi=.35); a = np.linspace(0, 2 * math.pi, 7); base = M.lathe('crown', [(.4, 0), (.75, .30), (1., .55), (.8, .28), (.45, 0)], m, 9); base.hide_render = True
    for i in range(n):
        o = bpy.data.objects.new('crown', base.data); PL.S().collection.objects.link(o); per = r.uniform(.25, .5); f = r.random() * per; k = np.floor((t + f) / per); u = ((t + f) % per) / per; q = np.random.default_rng(seed * 977 + i); T = q.uniform(size=(int(k.max() - k.min()) + 2, 2)); j = (k - k.min()).astype(int); x = area[0] + (area[1] - area[0]) * T[j, 0]; y = area[2] + (area[3] - area[2]) * T[j, 1] ** 1.6
        G.record(o, 'location', np.stack([x, y, alt(x, y)], -1)); s = .05 * (.3 + .9 * u); G.record(o, 'scale', np.stack([s, s, .055 * np.sin(math.pi * u)], -1)); G.ve(o, u < .8)

def lightning(t, when, since, until, seed=4, wid=.10):
    """lightning drawn in the sky for an instant. Returns the strength of the flash per frame"""
    r = np.random.default_rng(seed); L = []; mat = MT.emitter('lightning', (.75, .88, 1), 60)
    def branch(a, b, w, nv):
        P = [np.array(a, float), np.array(b, float)]; amp = np.linalg.norm(P[1] - P[0]) * .13
        for _ in range(5): P = [q for i in range(len(P) - 1) for q in (P[i], (P[i] + P[i + 1]) / 2 + np.array([r.normal() * amp, 0, r.normal() * amp * .4]))] + [P[-1]]; amp *= .55
        L.append(M.pipe('lightning', P, np.linspace(w, w * .4, len(P)), mat, 5, False))
        if nv < 2:
            for _ in range(3): i = r.integers(6, len(P) - 6); branch(P[i], P[i] + np.array([r.normal() * 9, 0, -r.uniform(5, 12)]) * (.6 ** nv), w * .45, nv + 1)
    branch(since, until, wid, 0); f = sum(np.where(t >= when + d, np.exp(-np.maximum(t - when - d, 0) * q) * a, 0) for d, a, q in ((0, 1., 16), (.12, .7, 11), (.30, .35, 7))); [setattr(o, 'visible_shadow', False) for o in L]; G.ve(L, f > .22); return f

def sky(kind='storm'):
    """storm, day, afternoon or night. Returns the color and the strength of the sun"""
    a = dict(storm=('#6d7a80', '#1d262c', .85, (.80, .90, 1), 1.5), day=('#e3c9a2', '#4f93b8', 1.05, (1, .88, .70), 4.8), afternoon=('#f0a860', '#5a6f93', 1.0, (1, .66, .38), 4.6), night=('#26364a', '#070b14', .7, (.55, .70, 1), 1.0))[kind]; PL.sky_backdrop(a[0], a[1], a[2]); return a[3], a[4]
