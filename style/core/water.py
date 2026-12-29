"""Water: a surface with waves, rings that spread from a point, splashes and drips."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G

def reflection(enable=True):
    """turns on screen reflections (water and metal). Makes the frame a little slower."""
    e = PL.S().eevee; e.use_raytracing = enable
    if enable:
        try:
            e.ray_tracing_method = 'SCREEN'; o = e.ray_tracing_options; o.resolution_scale = '2'; o.trace_max_roughness = .35; o.use_denoise = True
        except Exception as x: print('reflection:', x)

def material(name='water', color='#0b1413', rug=.045, wave=1., esc=1., dirty=.35):
    """per-frame values in the material: TIMING (seconds) and RING (strength of the rings around CX, CY)"""
    m, N, b = MT.new(name); p = N.pos(); t = N.value('TIMING'); a = N.value('RING'); cx = N.value('CX'); cy = N.value('CY')
    s = N.new('SeparateXYZ'); N.L(p, s.inputs[0]); X, Y = s.outputs[0], s.outputs[1]
    def noise4(e, vel, det=3):
        n = N.new('TexNoise', noise_dimensions='4D'); N.L(p, n.inputs['Vector']); N.L(N.m('MULTIPLY', t, vel), n.inputs['W'])
        n.inputs['Scale'].default_value = e; n.inputs['Detail'].default_value = det; return n.outputs[0]
    dx, dy = N.m('SUBTRACT', X, cx), N.m('SUBTRACT', Y, cy); d = N.m('SQRT', N.m('ADD', N.m('MULTIPLY', dx, dx), N.m('MULTIPLY', dy, dy)))
    phase = N.m('SUBTRACT', N.m('MULTIPLY', d, 46 * esc), N.m('MULTIPLY', t, 9.)); ring = N.m('MULTIPLY', N.m('SINE', phase), N.m('MULTIPLY', a, N.m('EXPONENT', N.m('MULTIPLY', d, -1.7))))
    h = N.m('ADD', N.m('ADD', N.m('MULTIPLY', noise4(3.2 * esc, .55), 1.1 * wave), N.m('MULTIPLY', noise4(11 * esc, 1.1), .35 * wave)), N.m('MULTIPLY', ring, .55))
    N.L(N.bumps(h, .55, .045), b.inputs['Normal'])
    esp = N.ramp(noise4(6 * esc, .15, 6), .58, .74)
    N.L(N.mix(N.m('MULTIPLY', esp, dirty), color, '#4a3a26'), b.inputs['Base Color'])
    N.L(N.m('ADD', rug, N.m('MULTIPLY', esp, .35 * dirty)), b.inputs['Roughness']); b.inputs['IOR'].default_value = 1.33; b.inputs['Specular IOR Level'].default_value = .75
    return m

def surface(t, area, z=0., center=(0, 0), ring=0., **k):
    """area = (x0, x1, y0, y1); z and ring can be a number or one value per frame"""
    x0, x1, y0, y1 = area; m = material(**k); u, v = np.meshgrid(np.linspace(x0, x1, 60), np.linspace(y0, y1, 60), indexing='ij')
    o = M.grade('water', np.stack([u, v, 0 * u], -1), m, becomes=False)
    G.record(o, 'location', np.stack([0 * t, 0 * t, np.broadcast_to(np.asarray(z, float), t.shape)], -1))
    for name, val in (('TIMING', t - t[0]), ('RING', np.broadcast_to(np.asarray(ring, float), t.shape)), ('CX', center[0] + 0 * t), ('CY', center[1] + 0 * t)):
        G.record(m.node_tree, f'nodes["{name}"].outputs[0].default_value', val)
    return o

def droplet_mat():
    m = bpy.data.materials.get('droplet')
    if m: return m
    m = MT.simples('droplet', '#b9d0d2', .05); b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Alpha'].default_value = .55; m.surface_render_method = 'BLENDED'; return m

def drips(t, since, n, start, end, z0=0., seed=1, radius=.0045, go=None):
    """droplets that run off points around 'since' (position per frame) and fall into the water, between start and end"""
    r = np.random.default_rng(seed); base = M.sphere('droplet', 1., 2, droplet_mat()); base.hide_render = True; since = np.broadcast_to(np.asarray(since, float), (len(t), 3))
    for i in range(n):
        q = start + (end - start) * r.random() ** 1.6; k = int(np.clip(np.searchsorted(t, q), 0, len(t) - 1)); a = r.uniform(0, 2 * math.pi); d = (go or .17) * r.uniform(.75, 1.1)
        p0 = since[k] + np.array([math.cos(a) * d, math.sin(a) * d, r.uniform(-.08, .05)]); dt = np.maximum(t - q, 0); p = p0 + np.array([math.cos(a) * .12, math.sin(a) * .12, 0]) * dt[:, None]; p[:, 2] -= 4.9 * dt ** 2
        o = bpy.data.objects.new('droplet', base.data); PL.S().collection.objects.link(o); s = radius * r.uniform(.6, 1.5); G.record(o, 'location', p); G.record(o, 'scale', np.stack([s + 0 * t, s + 0 * t, s * (1 + np.minimum(dt * 9, 2.2))], -1)); G.ve(o, (t > q) & (p[:, 2] > z0))

def spatter(t, q0, center, n=60, strength=1., z0=0., seed=2):
    """water that jumps sideways when something goes in or comes out"""
    r = np.random.default_rng(seed); base = M.sphere('droplet_r', 1., 2, droplet_mat()); base.hide_render = True
    for i in range(n):
        q = q0 + .25 * r.random(); a = r.uniform(0, 2 * math.pi); v = np.array([math.cos(a), math.sin(a), 0]) * r.uniform(.3, 1.1) * strength + np.array([0, 0, r.uniform(.8, 2.3) * strength]); dt = np.maximum(t - q, 0)
        p = np.array(center) + np.array([math.cos(a), math.sin(a), 0]) * .16 + v * dt[:, None]; p[:, 2] -= 4.9 * dt ** 2; o = bpy.data.objects.new('droplet', base.data); PL.S().collection.objects.link(o); s = r.uniform(.003, .010); o.scale = (s, s, s * 1.4); G.record(o, 'location', p); G.ve(o, (t > q) & (p[:, 2] > z0 - .02))
