# Stage: scene, light, continuous camera and takes. Each take builds only what it needs, in a window of frames.
import bpy, math, os, numpy as np
import base as B, recorder as G, timing as T, materials as MT
from mathutils import Vector
S = lambda: bpy.context.scene
def clean(): bpy.ops.wm.read_factory_settings(use_empty=True)
def prepare(L, A, fps, samples, blurring=True, sky=(.03, .16, .19), strength=1.):
    s = S(); r = s.render
    for e in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try: r.engine = e; break
        except TypeError: pass
    r.resolution_x, r.resolution_y, r.resolution_percentage = L, A, 100; r.fps = fps; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.use_persistent_data = True; r.use_file_extension = True
    for k in dir(r):
        if k.startswith('use_stamp'): setattr(r, k, False)
    e = s.eevee; e.taa_render_samples = samples; e.use_raytracing = False; e.use_shadows = True; e.shadow_pool_size = '1024'; e.shadow_step_count = 6; e.shadow_ray_count = 1; e.use_fast_gi = True; e.fast_gi_method = 'AMBIENT_OCCLUSION_ONLY'; e.fast_gi_distance = 1.2; r.use_motion_blur = blurring; r.motion_blur_shutter = .42
    s.view_settings.view_transform = 'AgX'
    try: s.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass
    w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (*sky, 1); b.inputs[1].default_value = strength; return b
def sky_backdrop(horizon, high, strength=1.):  # only the camera sees the gradient; the ambient light keeps the color given to prepare
    w = S().world; n = w.node_tree; o = next(x for x in n.nodes if x.type == 'OUTPUT_WORLD'); b = next(x for x in n.nodes if x.type == 'BACKGROUND'); N = MT.Nodes(n); v = N.new('TexCoord').outputs['Generated']; x = N.new('SeparateXYZ'); N.L(v, x.inputs[0]); nu = N.noise(N.scale(v, (1.5, 1.5, 5)), 1.6, 5, .6, .4); u = N.m('ADD', N.ramp(x.outputs[2], -.02, .55), N.m('MULTIPLY', N.m('SUBTRACT', nu, .5), .35)); c = N.new('Background'); N.L(N.mix(N.m('ADD', u, 0, hold=True), horizon, high), c.inputs[0]); c.inputs[1].default_value = strength; m = N.new('MixShader'); N.L(N.new('LightPath').outputs['Is Camera Ray'], m.inputs[0]); N.L(b.outputs[0], m.inputs[1]); N.L(c.outputs[0], m.inputs[2]); N.L(m.outputs[0], o.inputs[0])
def light(kind, pos, aim=None, strength=100., size_of=.5, color=(1, .86, .68), name='light', angle=60, shade=True):
    d = bpy.data.lights.new(name, kind); d.energy = strength; d.color = color; d.use_shadow = shade
    if kind == 'AREA': d.size = size_of
    elif kind == 'SUN': d.angle = size_of
    else: d.shadow_soft_size = size_of
    if kind == 'SPOT': d.spot_size = math.radians(angle); d.spot_blend = .7
    o = bpy.data.objects.new(name, d); S().collection.objects.link(o); o.location = pos
    if aim is not None: o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(aim) - Vector(pos)).to_track_quat('-Z', 'Y')
    return o
def animate_strength(o, v): G.record(o.data, 'energy', v)
def follow(o, pos, aim=None):  # light or object by series; with aim, points -Z
    G.record(o, 'location', pos)
    if aim is not None: G.record(o, 'rotation_quaternion', B.continuous(np.array([tuple((Vector(a) - Vector(p)).to_track_quat('-Z', 'Y')) for p, a in zip(pos, aim)])))
# ---------- camera ----------
def hermite(t, k, v, hard=None):  # goes through all the keys without stopping at them; the tangent is limited so it does not overshoot
    k, v = np.asarray(k, float), np.asarray(v, float); n = len(k)
    if n == 1: return np.repeat(v, len(t), 0)
    h = np.diff(k); d = np.diff(v, axis=0) / h[:, None]; m = np.empty_like(v); m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        a, b = d[i - 1], d[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; same = a * b > 0; m[i] = np.where(same, (w1 + w2) / (w1 / np.where(same, a, 1) + w2 / np.where(same, b, 1)), 0) * .75 + (a * h[i] + b * h[i - 1]) / (h[i - 1] + h[i]) * .25
    for i, c in enumerate(hard or []):
        if c: m[i] = 0
    i = np.clip(np.searchsorted(k, t, 'right') - 1, 0, n - 2); hh = h[i][:, None]; u = ((t - k[i]) / h[i])[:, None]; outside = np.clip(u, 0, 1); f = outside; y = (2*f**3-3*f**2+1) * v[i] + (f**3-2*f**2+f) * hh * m[i] + (-2*f**3+3*f**2) * v[i+1] + (f**3-f**2) * hh * m[i+1]
    return y + np.where(u < 0, u * hh * m[0], 0) + np.where(u > 1, (u - 1) * hh * m[-1], 0)
def camera(t, keyed, m, shake=1., shakes=(), focus=None):
    """keys: [{t, pos, aim, lens, up, turn}]. shake = breathing hand. shakes: [(second, strength)]."""
    k = [T.sec(c['t'], m) for c in keyed]; grab = lambda n, pad: hermite(t, k, np.array([np.atleast_1d(c.get(n, pad)) for c in keyed], float), [c.get('stop') for c in keyed]); P, A = grab('pos', None), grab('aim', None); L = grab('lens', 35)[:, 0]; U = grab('up', (0, 0, 1)); g = np.radians(grab('turn', 0)[:, 0]); D = np.linalg.norm(A - P, axis=1); z = B.nz(P - A)
    amp = np.radians(.14) * shake * (35 / L); y = B.noise_v(t, .35, 41, 3) * amp[:, None]; ab = np.zeros((len(t), 3))
    for q, f in shakes: dt = t - q; e = np.where(dt >= 0, np.exp(-np.maximum(dt, 0) * 6.5), 0) * f; ab += np.stack([np.sin(dt * 71), np.sin(dt * 57 + 1), np.sin(dt * 43 + 2) * .5], -1) * np.radians(.9) * e[:, None]
    y = y + ab; x = B.nz(np.cross(U, z)); u = np.cross(z, x); M = np.stack([x, u, z], -1); Q = B.m2q(M); Q = B.qm(Q, B.qm(B.qa((1, 0, 0), y[:, 0]), B.qm(B.qa((0, 1, 0), y[:, 1]), B.qa((0, 0, 1), y[:, 2] * .6 + g)))); d = bpy.data.cameras.new('camera'); o = bpy.data.objects.new('camera', d); S().collection.objects.link(o); S().camera = o; o.rotation_mode = 'QUATERNION'; d.sensor_fit = 'AUTO'; d.sensor_width = 36; d.clip_start = .02; d.clip_end = 600
    P = P + B.noise_v(t, .28, 77, 3) * .004 * shake * np.minimum(D, 4)[:, None]; G.record(o, 'location', P); G.record(o, 'rotation_quaternion', B.continuous(Q)); G.record(d, 'lens', L)
    ab_ = grab('aperture', 0)[:, 0]
    if ab_.max() > 0: d.dof.use_dof = True; G.record(d.dof, 'focus_distance', grab('focus', None)[:, 0] if any('focus' in c for c in keyed) else D); G.record(d.dof, 'aperture_fstop', np.maximum(ab_, .1) if ab_.min() > 0 else np.where(ab_ > .05, ab_, 60))
    return o, P, A
def join(name, obs, visible=True):  # collection with only these objects
    c = bpy.data.collections.new(name); visible and S().collection.children.link(c)
    for o in obs: [k.objects.unlink(o) for k in list(o.users_collection)]; c.objects.link(o)
    return c
def bring(path, name):  # saved character -> scene. returns a dict by nickname
    with bpy.data.libraries.load(os.path.abspath(path)) as (since, stop): stop.objects = [n for n in since.objects]
    R = {}
    for o in stop.objects:
        if o is None: continue
        S().collection.objects.link(o); R[o.name.replace(name, '').strip('_').split('.')[0] or 'arm'] = o
    v = bpy.data.objects.new(name + '_place', None); S().collection.objects.link(v); a = R['arm']; mw = a.matrix_world.copy(); a.parent = v; a.matrix_world = mw; R['place'] = v
    for x in ('L', 'R'):  # eye attached to the head, now with the skeleton moving
        for k in R[f'eye_{x}'].constraints:
            if k.type == 'CHILD_OF': k.target = a
    if 'hat' in R:  # hat on the head by default
        h = R['hat']; k = h.constraints.new('CHILD_OF'); k.name = 'head'; k.target = a; k.subtarget = 'Bip01 Head'; bpy.context.view_layer.update(); k.inverse_matrix = (a.matrix_world @ a.data.bones['Bip01 Head'].matrix_local).inverted()
    return R
