# Ready meshes: grid, tube, stone, box, pipe. Everything in numpy.
import bpy, math, numpy as np
import base as B
def obj(name, V, F, mat=None, smooth=True, col=None, uv=None):
    me = bpy.data.meshes.new(name); V = np.asarray(V, np.float32); F = np.asarray(F, np.int32) if not isinstance(F, list) or (len(F) and len({len(f) for f in F}) == 1) else F
    if isinstance(F, np.ndarray) and len(F):
        n, k = F.shape; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(n * k); me.loops.foreach_set('vertex_index', F.ravel()); me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(n, dtype=np.int32) * k); me.update(calc_edges=True); me.validate()
    else: me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(map(int, f)) for f in F])
    me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
    for m in (mat if isinstance(mat, (list, tuple)) else [mat] if mat else []): me.materials.append(m)
    o = bpy.data.objects.new(name, me); (col or bpy.context.scene.collection).objects.link(o); return o
def faces_grade(nu, nv, close_up_v=False):  # indices of an nu x nv grid
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if close_up_v else nv - 1), indexing='ij'); j2 = (j + 1) % nv; return np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + j2, i * nv + j2], -1).reshape(-1, 4)
def grade(name, P, mat=None, becomes=False, smooth=True, close_up=False, mask=None):  # P: (nu, nv, 3); mask (nu-1, nv-1) True = stays
    nu, nv = P.shape[:2]; F = faces_grade(nu, nv, close_up)
    if mask is not None: F = F[mask.reshape(-1)]
    return obj(name, P.reshape(-1, 3), F[:, ::-1] if becomes else F, mat, smooth)
def box(name, pos, size_of, mat=None, bevel=.01, turn=(0, 0, 0)):
    x, y, z = np.array(size_of) / 2; V = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; o = obj(name, V, F, mat, False); o.location = pos; o.rotation_euler = turn
    if bevel: m = o.modifiers.new('c', 'BEVEL'); m.width = min(bevel, min(size_of) * .3); m.segments = 2
    return o
def pipe(name, pts, r, mat=None, sides=10, lid=True):  # tube along points; r number or list
    P = np.asarray(pts, float); n = len(P); T = B.nz(np.gradient(P, axis=0)); r = np.broadcast_to(np.asarray(r, float), (n,)); u = np.array([0, 0, 1.]) if abs(T[0][2]) < .9 else np.array([1., 0, 0]); X = []
    for i in range(n): u = B.nz(u - (u @ T[i]) * T[i]); w = np.cross(T[i], u); a = np.linspace(0, 2 * math.pi, sides, endpoint=False); X.append(P[i] + r[i] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w))
    V = np.concatenate(X); F = [tuple(f) for f in faces_grade(n, sides, True)]
    if lid: F += [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
    return obj(name, V, F, mat)
def lathe(name, profile, mat=None, n=32, pos=(0, 0, 0), smooth=True):  # solid of revolution: profile [(radius, z)]
    a = np.linspace(0, 2 * math.pi, n, endpoint=False); p = np.asarray(profile, float); V = np.stack([p[:, None, 0] * np.cos(a), p[:, None, 0] * np.sin(a), np.repeat(p[:, 1:2], n, 1)], -1); o = grade(name, V, mat, smooth=smooth, close_up=True); o.location = pos; return o
def sphere(name, r, sub=4, mat=None):
    import bmesh; b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=sub, radius=r); me = bpy.data.meshes.new(name); b.to_mesh(me); b.free(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); mat and me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def stone(name, size_of, seed=0, mat=None, sub=5, faceted=.55):  # broken stone: a sphere cut by planes + noise
    o = sphere(name, 1., sub, mat); n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); r = np.random.default_rng(seed); d = B.nz(r.normal(size=(16, 3))); k = r.uniform(1 - faceted * .75, 1.0, 16); s = (v @ d.T) / k; m = np.maximum(1, np.sort(s, 1)[:, -1]); v = v / m[:, None]; v = v * (1 + .10 * B.fbm(v * 1.7 + seed, 3, seed) + .035 * B.fbm(v * 6 + seed, 4, seed + 5))[:, None] * (np.asarray(size_of) / 2); o.data.vertices.foreach_set('co', v.ravel()); o.data.update(); return o
def apply(o, f):  # moves the vertices with a numpy function
    n = len(o.data.vertices); v = np.empty(n * 3); o.data.vertices.foreach_get('co', v); v = f(v.reshape(-1, 3)); o.data.vertices.foreach_set('co', np.asarray(v, np.float32).ravel()); o.data.update(); return o
def merge(name, obs):  # joins several objects into one, with modifiers applied, keeping materials and UV
    dg = bpy.context.evaluated_depsgraph_get(); V, F, M, mats, L, U = [], [], [], [], [], []; n = 0
    for o in obs:
        e = o.evaluated_get(dg); me = e.to_mesh(); k = len(me.vertices); v = np.empty(k * 3, np.float32); me.vertices.foreach_get('co', v); W = np.array(o.matrix_world); V.append(v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]); idx = [mats.index(m) if m in mats else (mats.append(m), len(mats) - 1)[1] for m in (s.material for s in o.material_slots)] or [0]; uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers and me.uv_layers[0].data.foreach_get('uv', uv); U.append(uv)
        for p in me.polygons: F.append([i + n for i in p.vertices]); M.append(idx[min(p.material_index, len(idx) - 1)]); L.append(p.use_smooth)
        n += k; e.to_mesh_clear()
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in np.concatenate(V)], [], F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', L); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.concatenate(U)); me.update(); r = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(r); [bpy.data.objects.remove(o) for o in obs]; return r
