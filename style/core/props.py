"""Hand props and bits of scenery that several scenes use."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G, body as CO
import earth as TE, helmet as CP, person as PS, load as K
C = B.keyed

def parent(name, L):
    v = bpy.data.objects.new(name, None); PL.S().collection.objects.link(v)
    for o in L: o.parent = v
    return v

def lunchbox():
    """tin lunchbox with a wire handle. The origin is the top of the handle"""
    me = MT.simples('tin_lunchbox', '#a9adab', .34, .9, vary=.25, esc=26); L = [M.lathe('tin', [(0, -.265), (.066, -.265), (.071, -.258), (.071, -.128), (.075, -.124), (.075, -.104), (.069, -.094), (.030, -.088), (.012, -.082), (.012, -.072), (0, -.068)], me, 40), M.lathe('trim', [(.0705, -.20), (.0735, -.196), (.0705, -.192)], me, 40)]
    L.append(M.pipe('strap', [(.075 * math.cos(a), 0, -.125 + .125 * math.sin(a)) for a in np.linspace(0, math.pi, 24)], .0026, me, 8)); L.append(M.pipe('grab', [(-.032, 0, -.001), (.032, 0, -.001)], .008, TE.wood(), 10)); return parent('lunchbox', L)

def pickaxe():
    """handle on the z axis, from -.45 to +.40, iron on top"""
    fe = MT.simples('iron_pickaxe', '#6c6a66', .38, .9, vary=.3, esc=20); a = np.linspace(-1, 1, 17); return parent('pickaxe', [M.pipe('handle', [(0, 0, -.45), (.004, 0, 0), (0, 0, .40)], [.017, .015, .021], TE.wood(), 12), M.pipe('iron', [(.30 * u, 0, .375 - .075 * u * u) for u in a], [.004 + .017 * (1 - abs(u) ** 1.5) for u in a], fe, 8), M.box('eye', (0, 0, .372), (.062, .05, .052), fe, .008)])

def card_since_brass(name='brass_card'):
    m = bpy.data.materials.get(name)
    if m: return m
    m = CP.metal(name, '#e2b862', '#b98a45', 0., .36); next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Metallic'].default_value = .62; return m

def diver():
    """a cast body with canvas suit and helmet. Returns (parts, helmet)"""
    D = PL.bring(f'{K.MODELS}/survivor.blend', 'SURVIVOR'); CP.dress(D); cap, L, bor = CP.helmet(); return D, cap, bor

def put_diver(D, cap, c, bor=None, far=None):
    G.body(D['arm'], c, D['place']); k = CO.I['Spine2']; q = B.qm(c.R[:, k], B.qc(CO.REP_R[k])); cap.rotation_mode = 'QUATERNION'; G.record(cap, 'location', c.hold('Spine2', (0, .005, 1.535))); G.record(cap, 'rotation_quaternion', B.continuous(q))
    if bor:  # air hose: leaves the back of the helmet and falls down the back
        a = np.array(cap['hose']); P = [a, a + (.006, .008, .022), a + (.012, .042, .026), a + (.012, .070, -.015), a + (.002, .072, -.14), a + (-.02, .050, -.34), a + (-.05, .060, -.62), a + (-.06, .10, -.95)] if far is None else [a, a + (.004, .02, .06), a + (-.02, .10, .09)] + [np.array(p) for p in far]
        o = M.pipe('hose', PL.hermite(np.linspace(0, 1, 60), np.linspace(0, 1, len(P)), np.array(P, float)), .0165, bor, 12); o.parent = cap

def boot(t, c, l, mat, lat):
    """diver's lead shoe attached to the foot"""
    k = CO.I[f'{l} Foot']; s = 1 if l == 'L' else -1; o = M.merge('boot', [M.box('sole', (0, -.045, .012), (.118, .325, .036), lat, .008), M.box('shoe_upper', (0, -.035, .062), (.108, .285, .075), mat, .030), M.box('beak', (0, -.170, .055), (.114, .075, .075), lat, .024), M.pipe('strip_off', [(-.056, -.03, .05), (-.050, -.03, .104), (0, -.03, .118), (.050, -.03, .104), (.056, -.03, .05)], .009, lat, 8)])
    p = c.P[:, k] ; q = B.qm(c.R[:, k], B.qc(CO.REP_R[k])); o.rotation_mode = 'QUATERNION'; G.record(o, 'location', p + B.qv(q, np.broadcast_to(np.array([s * .004, -.02, -.098]), (len(t), 3)))); G.record(o, 'rotation_quaternion', B.continuous(q)); return o

def candle(pos, t, strength=15, broad=1.):
    """candle standing at a fixed place (x, y, z) or in a hand (position per frame). Returns the light"""
    p = np.broadcast_to(np.asarray(pos, float), (len(t), 3)); wax = MT.simples('wax', '#e9dcb8', .5, sss=.4); v = M.lathe('candle', [(0, 0), (.011 * broad, 0), (.011 * broad, .10), (.008 * broad, .104), (0, .102)], wax, 16); G.record(v, 'location', p); f = M.lathe('flame', [(0, 0), (.006, .008), (.0085, .020), (.0055, .036), (0, .058)], MT.emitter('flame', (1, .52, .16), 45), 14); f.visible_shadow = False; tr = 1 + .10 * B.noise(t, 5, 3) + .06 * B.noise(t, 11, 4)
    G.record(f, 'location', p + np.array([0, 0, .108])); G.record(f, 'scale', np.stack([1 + 0 * t, 1 + 0 * t, tr], -1)); l = PL.light('POINT', (0, 0, 0), None, strength, .02, (1, .58, .26)); PL.follow(l, p + np.array([0, -.02, .15])); PL.animate_strength(l, strength * tr); return l

def ground_simples(soil, x, y, wet=0., alt=None):
    alt = alt or (lambda a, b: .05 * B.fbm(np.stack([np.asarray(a, float) * .35, np.asarray(b, float) * .35, 0 * np.asarray(a, float)], -1), 4, 2) + .012 * B.fbm(np.stack([np.asarray(a, float) * 2.2, np.asarray(b, float) * 2.2, 0 * np.asarray(a, float)], -1), 3, 6)); TE.ground(soil, x, y, wet, alt=alt); return alt

def dust(t, points, n=10, seed=1, color='#b5623a', rise=.35):
    """puffs of dust. points = [(second, (x, y, z))]"""
    r = np.random.default_rng(seed); m = bpy.data.materials.get('dust' + color)
    if not m:
        m, N, b = MT.new('dust' + color); m.surface_render_method = 'DITHERED'; b.inputs['Base Color'].default_value = MT.lin(color); b.inputs['Roughness'].default_value = 1.; lw = N.new('LayerWeight'); lw.inputs['Blend'].default_value = .5; oi = N.new('ObjectInfo'); N.L(N.m('MULTIPLY', N.m('MULTIPLY', N.m('POWER', N.m('SUBTRACT', 1., lw.outputs['Facing']), 2.2), N.ramp(N.noise(N.pos(), 9, 4, .7), .35, .7)), N.m('MULTIPLY', oi.outputs['Alpha'], .42)), b.inputs['Alpha'])
    base = M.sphere('dust', 1., 3, m); base.hide_render = True
    for q, p in points:
        for i in range(n):
            o = bpy.data.objects.new('dust', base.data); PL.S().collection.objects.link(o); a = r.uniform(0, 6.283); v = np.array([math.cos(a), math.sin(a), 0]) * r.uniform(.15, .6); dt = np.maximum(t - q, 0); vi = r.uniform(.6, 1.1); u = np.clip(dt / vi, 0, 1); s = r.uniform(.05, .11) * (.4 + 2.2 * u ** .5); o.visible_shadow = False
            G.record(o, 'location', np.array(p) + v * (1 - np.exp(-2.6 * dt))[:, None] / 2.6 + np.array([0, 0, 1.]) * (rise * u * r.uniform(.4, 1.))[:, None]); G.record(o, 'scale', np.stack([s, s, s * .7], -1)); G.record(o, 'color', np.stack([1 + 0 * t] * 3 + [(1 - u) ** 1.5], -1)); G.ve(o, (t >= q) & (u < 1))
