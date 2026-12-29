# Earth and cave. World in meters: x along the tunnel (exit at +x), -y = camera side of the cut, z = 0 at the grass.
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G
PX = np.array([-2.0, -1.55, -1.1, -.6, -.1, .5, 1.1, 1.8, 2.5, 3.4, 5.0, 7.5, 10, 13, 16, 18.2, 20]); CH = np.array([-18.7, -18.55, -18.0, -17.05, -16.80, -16.80, -16.80, -16.78, -16.62, -16.35, -15.9, -13.9, -11.2, -7.8, -4.7, -2.7, -1.6]); TE = np.array([-18.6, -17.3, -16.5, -16.26, -16.20, -16.17, -16.15, -16.10, -15.92, -15.55, -14.8, -12.3, -9.4, -5.9, -2.6, -.5, 1.0]); LA = np.array([.05, .28, .36, .37, .36, .36, .37, .40, .46, .55, .7, .9, 1., 1.1, 1.2, 1.3, 1.6])
SHAFT_X = [0, 0]; Z0 = -16.80; SHAFT = (2.6, 4.5); EASING = lambda x, v: PL.hermite(np.atleast_1d(np.asarray(x, float)), PX, v[:, None])[:, 0]
ground = lambda x: EASING(x, CH); ceiling = lambda x: EASING(x, TE); wid = lambda x: EASING(x, LA)
def columns(x0, x1): x = [x0]; [x.append(x[-1] + (.022 if -2 <= x[-1] < 3 else .06 if x[-1] < 5 and x[-1] > -3 else .16)) for _ in range(9999) if x[-1] < x1]; return np.array(x)
def earth(name='earth', dark=1., bottom=None):  # layers by world height: turf, clay with cobbles, sandstone, limestone in beds with joints
    m, N, b = MT.new(name); p = N.pos(); s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); X_, Z_ = s.outputs[0], s.outputs[2]; w = N.noise(p, .55, 5, .6); w2 = N.noise(p, 2.6, 5, .62); z = N.m('ADD', Z_, N.m('ADD', N.m('MULTIPLY', N.m('SUBTRACT', w, .5), 1.7), N.m('MULTIPLY', N.m('SUBTRACT', w2, .5), .35))); thin = N.noise(N.scale(p, (1, 1, 7)), 1.7, 6, .65); grain = N.noise(p, 26, 5, .7); stain = N.noise(p, 1.3, 6, .65, .5)
    def line(v, l, q=1.): f = N.m('FRACT', v); return N.ramp(N.m('MINIMUM', f, N.m('SUBTRACT', 1., f)), 0, l, q, 0)
    def chance(v): n = N.new('TexWhiteNoise', noise_dimensions='1D'); N.L(v, n.inputs['W']); return n.outputs['Value']
    n1 = N.new('TexNoise', noise_dimensions='1D'); N.L(Z_, n1.inputs['W']); n1.inputs['Scale'].default_value = .55; n1.inputs['Detail'].default_value = 2; zb = N.m('ADD', N.m('ADD', N.m('DIVIDE', Z_, .95), N.m('MULTIPLY', n1.outputs[0], 4.2)), N.m('MULTIPLY', N.m('SUBTRACT', w2, .5), .5)); bi = N.m('FLOOR', zb); r1 = chance(bi); jx = N.m('ADD', N.m('ADD', N.m('MULTIPLY', X_, N.m('ADD', .22, N.m('MULTIPLY', r1, .42))), N.m('MULTIPLY', r1, 7.3)), N.m('MULTIPLY', N.m('SUBTRACT', w2, .5), .30)); r2 = chance(N.m('ADD', N.m('MULTIPLY', bi, 13.7), N.m('FLOOR', jx))); break_up = N.ramp(stain, .38, .56); lh, lv = line(zb, .045), N.m('MULTIPLY', line(jx, .012), N.m('MULTIPLY', break_up, .8)); join_ = N.m('MAXIMUM', N.m('MULTIPLY', lh, .85), lv)
    cal = N.mix(N.m('ADD', N.m('MULTIPLY', thin, .45), N.m('ADD', N.m('MULTIPLY', r2, .25), N.m('MULTIPLY', stain, .35))), '#4f483f', '#96897a'); cal = N.mix(N.m('MULTIPLY', N.ramp(stain, .55, .75), .35), cal, '#8a6a48'); cal = N.mix(N.m('MULTIPLY', join_, .75), cal, '#17130f')
    lam = line(N.m('ADD', N.m('DIVIDE', Z_, .33), N.m('MULTIPLY', w2, .9)), .10); are = N.mix(N.m('ADD', N.m('MULTIPLY', thin, .6), N.m('MULTIPLY', stain, .4)), '#6b533a', '#a38a63'); are = N.mix(N.m('MULTIPLY', lam, N.m('MULTIPLY', break_up, .45)), are, '#5a3f26'); bar = N.mix(N.m('ADD', N.m('MULTIPLY', stain, .7), N.m('MULTIPLY', thin, .3)), '#533526', '#7d5540')
    pd = N.new('VectorMath', operation='ADD'); N.L(N.scale(p, (1, 1, 1.45)), pd.inputs[0]); dn = N.new('TexNoise'); N.L(p, dn.inputs['Vector']); dn.inputs['Scale'].default_value = 5; ds = N.new('VectorMath', operation='SCALE'); N.L(dn.outputs[1], ds.inputs[0]); ds.inputs['Scale'].default_value = .16; N.L(ds.outputs[0], pd.inputs[1]); vo = N.new('TexVoronoi'); vo.inputs['Scale'].default_value = 2.3; N.L(pd.outputs[0], vo.inputs['Vector']); sc = N.new('SeparateColor'); N.L(vo.outputs['Color'], sc.inputs[0]); radius = N.m('MULTIPLY', N.m('POWER', sc.outputs[0], 3.), .34); sx = N.m('MULTIPLY', N.m('SUBTRACT', radius, vo.outputs['Distance']), 30, hold=True); bar = N.mix(sx, bar, N.mix(sc.outputs[1], '#6e6252', '#a08f78')); tur = N.mix(grain, '#2a1b10', '#1a110a')
    t1, t2, t3 = N.ramp(z, -9.3, -8.9), N.ramp(z, -4.2, -3.95), N.ramp(z, -.75, -.5); c = N.mix(t3, N.mix(t2, N.mix(t1, cal, are), bar), tur); c = N.mix(N.m('MULTIPLY', N.ramp(grain, .60, .30), .55), c, '#1a120c')
    if dark != 1: c = N.mix(1., c, (dark,) * 3, 'MULTIPLY')
    if bottom: c = N.mix(1., c, N.mix(N.ramp(Z_, -17.5, -1.), (bottom,) * 3, (1., 1., 1.)), 'MULTIPLY')
    N.L(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .9; b.inputs['Specular IOR Level'].default_value = .25; nc = N.m('SUBTRACT', 1., t1); h = N.m('ADD', N.m('ADD', N.m('MULTIPLY', thin, .5), N.m('MULTIPLY', grain, .4)), N.m('ADD', N.m('MULTIPLY', N.m('MULTIPLY', join_, nc), -.9), N.m('ADD', N.m('MULTIPLY', N.m('MULTIPLY', r2, nc), .5), N.m('MULTIPLY', N.m('MULTIPLY', sx, N.m('MULTIPLY', t2, N.m('SUBTRACT', 1., t3))), .5)))); N.L(N.bumps(h, .85, .05), b.inputs['Normal']); return m
def rock(name='rock', wet=.5, color=('#8f7d64', '#4d4236')):
    m, N, b = MT.new(name); p = N.pos(); g = N.noise(p, 2.2, 6, .6, .5); f = N.noise(p, 17, 6, .66); est = N.noise(N.scale(p, (1.2, 1.2, 9)), 2.2, 4, .55); c = N.mix(N.m('ADD', N.m('MULTIPLY', g, .55), N.m('MULTIPLY', est, .45)), *color); nz = N.new('SeparateXYZ'); N.L(N.new('NewGeometry').outputs['Normal'], nz.inputs[0]); mud = N.m('MULTIPLY', N.ramp(nz.outputs[2], .35, .85), N.ramp(f, .30, .62)); c = N.mix(N.m('MULTIPLY', mud, .8), c, '#3b2616'); c = N.mix(N.m('MULTIPLY', N.ramp(f, .52, .30), .6), c, '#17110c'); N.L(c, b.inputs['Base Color'])
    um = N.ramp(N.noise(p, 3.1, 4, .6), .58 - wet * .2, .72 - wet * .2); N.L(N.m('SUBTRACT', .85, N.m('MULTIPLY', um, .55)), b.inputs['Roughness']); fr = N.voronoi(N.scale(p, (1, 1, 1.6)), 5, 'DISTANCE_TO_EDGE'); h = N.m('ADD', N.m('ADD', N.m('MULTIPLY', g, 1.2), N.m('MULTIPLY', f, .45)), N.m('MULTIPLY', N.ramp(fr, 0, .06), .12)); N.L(N.bumps(h, .85, .035), b.inputs['Normal']); return m
def amp(x): return np.interp(x, [-2, 2.2, 4, 20], [.055, .06, .13, .3])
WIDE = [1.]
def profile(x, th, cut_at=None):  # point of the tunnel: x (nu,), th (nu, nv)
    zc = (ground(x) + ceiling(x)) / 2; h = (ceiling(x) - ground(x)) / 2; w = wid(x) * WIDE[0]; c, s = np.cos(th), np.sin(th); e = .72; y = w[:, None] * np.sign(c) * abs(c) ** e; z = zc[:, None] + h[:, None] * np.sign(s) * abs(s) ** e; X = np.repeat(x[:, None], th.shape[1], 1); P = np.stack([X, y, z], -1); n = np.stack([0 * c, c, s], -1); q = P * np.array([1.5, 2.2, 2.2]); d = B.fbm(q, 3, 3) * 1.15 + .42 * B.fbm(P * 7, 4, 9); bench = np.round((P[..., 2] + .12 * B.fbm(P * 1.2, 2, 5)) * 7) / 7 - P[..., 2]
    floor = np.clip((zc[:, None] - .1 - z) / (h[:, None] * .7), 0, 1); a = amp(x)[:, None] * (1 - .62 * floor); return P + n * (d * a + abs(bench) * .35 * a / .06 * (1 - floor) * .5)[..., None]
def tunnel(x0, x1, mat, view='side', yc=-.375, zcut=-16.30, nv=150, wide=1.24):
    """view: 'side' removes the front wall and cuts the earth upright; 'top' removes the ceiling and cuts it flat; 'closed' whole tube."""
    WIDE[0] = wide if view == 'side' else wide if view == 'top' and wide != 1.24 else 1.; x = columns(x0, x1); w = wid(x) * WIDE[0]; zc = (ground(x) + ceiling(x)) / 2; h = (ceiling(x) - ground(x)) / 2; u = np.linspace(0, 1, nv)[None]
    if view == 'closed': th = np.repeat(np.linspace(0, 2 * math.pi, nv, endpoint=False)[None], len(x), 0); return M.grade('tunnel', profile(x, th), mat, close_up=True, becomes=True), None, None, x
    if view == 'side': r = np.clip(-yc / np.maximum(w, 1e-3), -1, 1) ** (1 / .72); a = np.pi - np.arccos(np.clip(r, 0, 1)); a = a[:, None]; th = a * (1 - 2 * u); P = profile(x, th); k = np.minimum(u, 1 - u) / .03; k = np.clip(k, 0, 1); P[..., 1] = P[..., 1] * k + yc * (1 - k); P[..., 1] = np.maximum(P[..., 1], yc); o = M.grade('tunnel', P, mat, becomes=False); return o, P[:, 0], P[:, -1], x
    r = np.clip((zcut - zc) / h, -1, 1); a = np.arcsin(np.sign(r) * abs(r) ** (1 / .72))[:, None]; th = a - (np.pi + 2 * a) * u; P = profile(x, th); k = np.clip(np.minimum(u, 1 - u) / .03, 0, 1); P[..., 2] = np.minimum(P[..., 2] * k + zcut * (1 - k), zcut); o = M.grade('tunnel', P, mat, becomes=False); return o, P[:, 0], P[:, -1], x
def band(name, edge, far, mat, lines=60, pot=1.6, becomes=False, mask=None):  # cut earth between the edge of the tunnel and a distant line
    u = np.linspace(0, 1, lines)[None, :, None] ** pot; P = edge[:, None] * (1 - u) + far[:, None] * u; return M.grade(name, P, mat, becomes=becomes, mask=mask)
def cut_at_side(up, low, x, mat, top=lambda x: 0 * x, bottom=-24., shaft=True):
    a = up.copy(); a[:, 2] = top(x); b = low.copy(); b[:, 2] = bottom; k = (x[:-1] >= SHAFT[0]) & (x[:-1] < SHAFT[1]); mask = np.repeat(~k[:, None], 59, 1); r = [band('cut_at_up', up, a, mat, becomes=True, mask=mask if shaft else None), band('cut_at_low', low, b, mat)]
    i = np.where(k)[0]; i = np.r_[i, i[-1] + 1]; SHAFT_X[:] = [float(x[i[0]]), float(x[i[-1]])]; return r, (up[i], a[i])
def pebbles(n, area, zf, mat, seed=5, size_of=(.012, .06), name='gravel'):  # area (x0, x1, y0, y1)
    r = np.random.default_rng(seed); base = [M.stone(f'{name}_{k}', (1, .8, .7), seed * 31 + k, mat, 2, .7) for k in range(7)]; L = []
    for k in range(n): o = bpy.data.objects.new(f'{name}_c', base[k % 7].data); PL.S().collection.objects.link(o); s = size_of[0] + (size_of[1] - size_of[0]) * r.random() ** 3; x, y = r.uniform(*area[:2]), r.uniform(*area[2:]); o.scale = (s,) * 3; o.location = (x, y, zf(x, y) + s * .25); o.rotation_euler = r.uniform(0, 6.28, 3); L.append(o)
    for o in L:
        if o.location.z > Z0 + .30 and o.location.x < 2.2: o.hide_render = True
    for o in base: o.location = (0, 0, -60); o.hide_render = True
    return L
def bottom_dark(mat, x0=-9., x1=-1.98, z=-16.30):  # closes the earth before the shaft and below
    P = np.array([[[x0, -6, z], [x0, 6, z]], [[x1, -6, z], [x1, 6, z]]]); M.grade('slab_shaft', P, mat, becomes=True); M.grade('sob', np.array([[[-12, -8, -19.2], [-12, 8, -19.2]], [[24, -8, -19.2], [24, 8, -19.2]]]), mat, becomes=True)
def height_floor(o):  # height of the real ground at (x, y), from the mesh
    from mathutils.bvhtree import BVHTree; from mathutils import Vector
    me = o.data; b = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    def f(x, y, z0=None):
        z0 = z0 if z0 is not None else max(-16.45, float(ground(x)[0] + ceiling(x)[0]) / 2); q = b.ray_cast(Vector((float(x), float(y), z0)), Vector((0, 0, -1)))[0]; return q.z if q else Z0
    return f
# ---------- kerosene lantern ----------
def lantern(name='lantern', s=1.):
    me = MT.simples('tin', '#5a4a38', .38, .85, vary=.35, esc=30); vi = bpy.data.materials.get('glass_lantern') or MT.simples('glass_lantern', '#fff4e0', .06); b = next(n for n in vi.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Alpha'].default_value = .16; vi.surface_render_method = 'BLENDED'; fg = MT.emitter('flame_' + name, (1, .50, .14), 60)
    L = [M.lathe('base', [(0, 0), (.062, 0), (.068, .008), (.068, .05), (.060, .062), (.03, .070), (.024, .088), (.030, .094), (0, .094)], me), M.lathe('glass', [(.026, .092), (.044, .118), (.047, .145), (.036, .178), (.028, .192)], vi), M.lathe('lid', [(.034, .190), (.036, .200), (.026, .214), (.024, .236), (.034, .240), (.030, .250), (0, .254)], me)]
    for l in (-1, 1): L.append(M.pipe('rod', [(l * .060, 0, .05), (l * .066, 0, .10), (l * .064, 0, .17), (l * .045, 0, .22), (l * .022, 0, .232)], .0045, me))
    L.append(M.pipe('strap', [(.064 * math.cos(a), 0, .16 + .16 * math.sin(a)) for a in np.linspace(.0, math.pi, 22)], .0022, me)); ch = M.lathe('flame', [(0, .098), (.007, .105), (.0095, .118), (.006, .135), (0, .156)], fg, 14); v = bpy.data.objects.new(name, None); PL.S().collection.objects.link(v); v.scale = (s,) * 3
    for o in L + [ch]: o.parent = v
    ch.visible_shadow = False; L[1].visible_shadow = False  # the flame and the glass do not block their own light
    return v, ch, L
