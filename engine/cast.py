# Builds a main character (body + face + eyes + hair, eyebrows, eyelashes and beard as strands) and saves a .blend. blender -b --factory-startup --python engine/cast.py -- <cast.json> <name> <tex folder> <output.blend>
import bpy, bmesh, sys, os, math, glob, json, numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQ); import materials as MT
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PC = AQ + '/assets/'; GE = PC + 'people/'
def _img(p, is_data=False): i = bpy.data.images.load(os.path.abspath(p), check_existing=True); i.colorspace_settings.name = 'Non-Color' if is_data else 'sRGB'; return i
def skin(m, color, normal, sss=.12, rug=.47):
    m.use_nodes = True; n = m.node_tree; n.nodes.clear(); A = n.nodes.new; L = n.links.new; s = A('ShaderNodeOutputMaterial'); b = A('ShaderNodeBsdfPrincipled'); L(b.outputs[0], s.inputs[0]); c = A('ShaderNodeTexImage'); c.image = _img(color); c.interpolation = 'Cubic'; L(c.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rug; b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (1, .32, .18); b.inputs['Subsurface Scale'].default_value = .02; b.inputs['Coat Weight'].default_value = .06; b.inputs['Coat Roughness'].default_value = .3
    if normal:
        t = A('ShaderNodeTexImage'); t.image = _img(normal, True); t.interpolation = 'Cubic'; k = A('ShaderNodeNormalMap'); k.inputs['Strength'].default_value = .8; L(t.outputs[0], k.inputs['Color']); po = A('ShaderNodeTexNoise'); po.inputs['Scale'].default_value = 900; po.inputs['Detail'].default_value = 3; tc = A('ShaderNodeTexCoord'); L(tc.outputs['Object'], po.inputs['Vector']); bu = A('ShaderNodeBump'); bu.inputs['Strength'].default_value = .12; bu.inputs['Distance'].default_value = .0006; L(po.outputs[0], bu.inputs['Height']); L(k.outputs[0], bu.inputs['Normal']); L(bu.outputs[0], b.inputs['Normal'])
    return m
def tx(name, f): return next(iter(glob.glob(f'{GE}{name}/*_{f}.*')), None)
def load_now(name, sub=2):  # raw character, with its own textures
    before = set(bpy.data.objects); bpy.ops.wm.fbx_import(filepath=f'{GE}{name}/{name}.fbx'); nv = [o for o in bpy.data.objects if o not in before]; arm = next(o for o in nv if o.type == 'ARMATURE'); ma = next(o for o in nv if o.type == 'MESH')
    for m in ma.data.materials:
        p = 'head' if 'head' in m.name else 'opacity' if 'opacity' in m.name else 'body'
        if p != 'opacity': skin(m, tx(name, p + '_color'), tx(name, p + '_normal'), .12 if p == 'head' else 0, .47 if p == 'head' else .8)
        else:
            m.use_nodes = True; n = m.node_tree; n.nodes.clear(); s = n.nodes.new('ShaderNodeOutputMaterial'); b = n.nodes.new('ShaderNodeBsdfPrincipled'); n.links.new(b.outputs[0], s.inputs[0]); b.inputs['Roughness'].default_value = .6; m.surface_render_method = 'DITHERED'; t = tx(name, 'opacity_color')
            if t: c = n.nodes.new('ShaderNodeTexImage'); c.image = _img(t); n.links.new(c.outputs[0], b.inputs['Base Color']); n.links.new(c.outputs[1], b.inputs['Alpha'])
            else: b.inputs['Alpha'].default_value = 0
    for f in ma.data.polygons: f.use_smooth = True
    if sub: k = ma.modifiers.new('smooth', 'SUBSURF'); k.levels = k.render_levels = sub
    return dict(arm=arm, mesh=ma)
def so(obj, part):  # keeps only the faces of one material
    me = obj.data; k = [i for i, m in enumerate(me.materials) if part in m.name][0]; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index != k], context='FACES'); b.to_mesh(me); b.free(); m = me.materials[k]; me.materials.clear(); me.materials.append(m); me.polygons.foreach_set('material_index', [0] * len(me.polygons)); me.update()
def sphere(p): M = np.c_[2 * p, np.ones(len(p))]; s = np.linalg.lstsq(M, (p ** 2).sum(1), rcond=None)[0]; return s[:3], math.sqrt(s[3] + s[:3] @ s[:3])
nor = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9); sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
def mat_strand(name, root, tip, rug=.5):
    m, N, b = MT.new(name); f = N.m('MULTIPLY_ADD', N.attr('along', 'Fac'), .55, N.m('MULTIPLY', N.attr('chance', 'Fac'), .5)); N.L(N.mix(f, tuple(root), tuple(tip)), b.inputs['Base Color']); b.inputs['Roughness'].default_value = rug; b.inputs['Specular IOR Level'].default_value = .22; return m
def build(name, F, TX):
    rng = np.random.default_rng(F.get('random_seed', 11)); T = lambda s: f'{TX}/{name}_{s}.png'; ID = name.upper()
    A = load_now(F['body']); arm, body = A['arm'], A['mesh']
    if F['head'] == F['body']: cab = body.copy(); cab.data = body.data.copy(); bpy.context.collection.objects.link(cab)
    else:
        C = load_now(F['head']); cab = C['mesh']; bpy.context.view_layer.update(); print('skeleton difference (m)', round(max((A['arm'].matrix_world @ b.head_local - C['arm'].matrix_world @ C['arm'].data.bones[b.name].head_local).length for b in A['arm'].data.bones if b.name in C['arm'].data.bones), 5)); next(m for m in cab.modifiers if m.type == 'ARMATURE').object = arm; Mw = cab.matrix_world.copy(); cab.parent = arm; cab.matrix_world = Mw; bpy.data.objects.remove(C['arm'])
    so(body, 'body'); so(cab, 'head'); arm.name = ID; body.name = ID + '_body'; cab.name = ID + '_face'
    if F['head'] == F['body']: cab.data.materials[0] = cab.data.materials[0].copy()
    mr, mb = cab.data.materials[0], body.data.materials[0]; skin(mr, T('face'), tx(F['head'], 'head_normal'), .16, .46); skin(mb, T('body'), tx(F['body'], 'body_normal'), 0, .85); mr.name, mb.name = ID + '_skin', ID + '_clothing'
    N = MT.Nodes(mr.node_tree); b = next(n for n in N.nt.nodes if n.type == 'BSDF_PRINCIPLED'); im = lambda s: (lambda n: (setattr(n, 'image', _img(T(s), True)), n.outputs[0])[1])(N.new('TexImage')); N.L(N.ramp(im('hair'), 0, 1, .44, .95), b.inputs['Roughness']); es = im('shine'); N.L(N.m('MULTIPLY', es, .5), b.inputs['Specular IOR Level']); N.L(N.m('MULTIPLY', es, .06), b.inputs['Coat Weight'])
    N = MT.Nodes(mb.node_tree); b = next(n for n in N.nt.nodes if n.type == 'BSDF_PRINCIPLED'); im = lambda s: (lambda n: (setattr(n, 'image', _img(T(s), True)), n.outputs[0])[1])(N.new('TexImage')); pl = im('skin'); N.L(N.ramp(pl, 0, 1, .88, .47), b.inputs['Roughness']); N.L(N.m('MULTIPLY', pl, .15), b.inputs['Subsurface Weight']); b.inputs['Sheen Weight'].default_value = .2; b.inputs['Sheen Roughness'].default_value = .4
    tec = N.noise(N.new('TexCoord').outputs['UV'], 700, 2); va = b.inputs['Normal'].links[0].from_socket; N.L(N.bumps(tec, .25, .001, va), b.inputs['Normal'])
    for o in (body, cab): o.add_rest_position_attribute = True
    for m in (mr, mb): MT.dirty(m, esc=9 if m is mb else 13)
    # ---------- face mesh ----------
    me = cab.data; MW = np.array(cab.matrix_world); IM = np.linalg.inv(MW); nv = len(me.vertices); co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ MW[:3, :3].T + MW[:3, 3]; me.calc_loop_triangles(); tr = np.array([t.vertices for t in me.loop_triangles]); tl = np.array([t.loops for t in me.loop_triangles]); uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); parent = list(range(nv))
    def f(x):
        while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
        return x
    for p in me.polygons:
        for v in p.vertices[1:]: parent[f(p.vertices[0])] = f(v)
    G = {}
    for v in range(nv): G.setdefault(f(v), []).append(v)
    G = sorted(G.values(), key=len, reverse=True); print('islands', [len(g) for g in G]); cand = [g for g in G[1:] if 40 < len(g) < 120 and co[g][:, 2].min() > 1.55 and co[g][:, 1].max() < -.02]; eyes = [g for g in cand if len(g) == 73] or cand[:2]
    # ---------- eyes ----------
    mo, No, bo = MT.new('eye'); t = No.new('TexImage'); t.image = _img(PC + 'eye.png'); t.interpolation = 'Cubic'; No.L(t.outputs[0], bo.inputs['Base Color']); bo.inputs['Roughness'].default_value = .35; bo.inputs['Coat Weight'].default_value = 1; bo.inputs['Coat Roughness'].default_value = .015; bo.inputs['Coat IOR'].default_value = 1.45; bo.inputs['Subsurface Weight'].default_value = .05; bo.inputs['Subsurface Scale'].default_value = .004
    vg = cab.vertex_groups.new(name='eye_old'); [vg.add(g, 1, 'REPLACE') for g in eyes]; mk = cab.modifiers.new('no_old_eye', 'MASK'); mk.vertex_group = 'eye_old'; mk.invert_vertex_group = True; cab.modifiers.move(len(cab.modifiers) - 1, 0); OL = []
    for g in eyes:
        c, r = sphere(co[g]); side = 'L' if c[0] > 0 else 'R'; print('eye', side, c.round(4), round(r, 4)); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=r); o = bpy.context.object; o.name = f'{ID}_eye_{side}'; q = o.data; v = np.array([w.co for w in q.vertices]); fr = -v[:, 1] / r; rho = np.hypot(v[:, 0], v[:, 2]) / r; v[:, 1] -= np.where(fr > 0, np.clip(1 - (rho / .50) ** 2, 0, 1), 0) * r * .085; [setattr(w, 'co', a) for w, a in zip(q.vertices, v)]; ul = q.uv_layers[0]
        for l in q.loops: a = v[l.vertex_index]; ul.data[l.index].uv = (.5 + a[0] / r * .5, .5 + a[2] / r * .5) if a[1] < 0 else (.02, .02)
        q.materials.append(mo); bpy.ops.object.shade_smooth(); o.location = c; o['radius'] = r; k = o.constraints.new('CHILD_OF'); k.target = arm; k.subtarget = 'Bip01 Head'; k.inverse_matrix = (arm.matrix_world @ arm.data.bones['Bip01 Head'].matrix_local).inverted(); OL.append(o)
    # ---------- strands ----------
    me.uv_layers[0].name = 'UVMap'; S0 = set(sum(eyes, [])); seed = np.array([not (set(t) & S0) for t in tr]); bv = BVHTree.FromPolygons([Vector(p) for p in co], [tuple(int(i) for i in t) for t in tr[seed]])
    def sampling(n, mask, cond, threshold=.5):
        ig = _img(T(mask), True); w, h = ig.size; px = np.empty(w * h * 4, np.float32); ig.pixels.foreach_get(px); px = px.reshape(h, w, 4)[..., 0]; a, b_, c = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]; cr = np.cross(b_ - a, c - a); ar = np.linalg.norm(cr, axis=1) * seed; i = rng.choice(len(tr), n * (30 if n > 2000 else 400), p=ar / ar.sum()); r1, r2 = np.sqrt(rng.random(len(i))), rng.random(len(i)); w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
        P = a[i] * w0[:, None] + b_[i] * w1[:, None] + c[i] * w2[:, None]; U = uv[tl[i, 0]] * w0[:, None] + uv[tl[i, 1]] * w1[:, None] + uv[tl[i, 2]] * w2[:, None]; Nn = cr[i] / (np.linalg.norm(cr[i], axis=1)[:, None] + 1e-12); ok = (px[(U[:, 1] * h).astype(int).clip(0, h - 1), (U[:, 0] * w).astype(int).clip(0, w - 1)] > threshold * (1 if threshold >= .5 else rng.random(len(P)) * 2 + .2)) & cond(P); k = np.where(ok)[0][:n]; return P[k], U[k], Nn[k]
    def strands(nm, U, X, radius, mat, tip=.25):
        n, k = X.shape[:2]; cd = bpy.data.hair_curves.new(nm); cd.add_curves([k] * n); L = X.reshape(-1, 3) @ IM[:3, :3].T + IM[:3, 3]; cd.attributes['position'].data.foreach_set('vector', L.ravel().astype(np.float32)); esc = 1 / np.linalg.norm(MW[:3, 0]); s = np.linspace(0, 1, k); rr = radius * (1 - (1 - tip) * s ** 2.2)[None] * (rng.uniform(.75, 1.25, n))[:, None] * esc
        a = cd.attributes.get('radius') or cd.attributes.new('radius', 'FLOAT', 'POINT'); a.data.foreach_set('value', rr.ravel().astype(np.float32)); a = cd.attributes.new('surface_uv_coordinate', 'FLOAT2', 'CURVE'); a.data.foreach_set('vector', U.ravel().astype(np.float32)); a = cd.attributes.new('chance', 'FLOAT', 'CURVE'); a.data.foreach_set('value', rng.random(n).astype(np.float32)); a = cd.attributes.new('along', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.tile(s, n).astype(np.float32))
        cd.surface = cab; cd.surface_uv_map = 'UVMap'; cd.materials.append(mat); o = bpy.data.objects.new(nm, cd); bpy.context.collection.objects.link(o); o.parent = cab; g = bpy.data.node_groups.get('stick') or bpy.data.node_groups.new('stick', 'GeometryNodeTree')
        if not g.nodes: g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); i, d, z = g.nodes.new('NodeGroupInput'), g.nodes.new('GeometryNodeDeformCurvesOnSurface'), g.nodes.new('NodeGroupOutput'); g.links.new(i.outputs[0], d.inputs[0]); g.links.new(d.outputs[0], z.inputs[0])
        o.modifiers.new('stick', 'NODES').node_group = g; return o
    def push(X, slack):
        Q = X.reshape(-1, 3)
        for i, p in enumerate(Q):
            q, nn, _, d = bv.find_nearest(Vector(p), .03)
            if q is not None and (Vector(p) - q).dot(nn) < slack: Q[i] = np.array(q + nn * slack)
        return Q.reshape(X.shape)
    c_ = F.get('hair', {}); cb, bg = c_.get('length', 1.), c_.get('messy', 1.); mc = mat_strand('hair_' + name, c_.get('root', (.009, .0055, .004)), c_.get('tip', (.04, .022, .013)), .56); so_ = F.get('eyebrow', {}); mp = mat_strand('fuzz_' + name, so_.get('root', (.012, .007, .005)), so_.get('tip', (.04, .022, .013)), .5); tz = co[:, 2].max()
    P, U, Nn = sampling(c_.get('strands', 15000), 'hair', lambda p: p[:, 2] > 1.56); print('strands', len(P), 'top', tz.round(3)); dz = tz - 1.80 if abs(tz - 1.80) < .12 else 0; top = sm(1.735 + dz, 1.785 + dz, P[:, 2]); front = sm(-.01, -.085, P[:, 1]) * top; comp = cb * (.010 + .012 * sm(1.66, 1.74, P[:, 2]) + .032 * top + .010 * front) * rng.uniform(.72, 1.12, len(P)); sidex = np.sign(P[:, 0]); nc = 700; cen = rng.choice(len(P), nc, replace=False); qual = np.concatenate([((q[:, None, :] - P[cen][None]) ** 2).sum(2).argmin(1) for q in np.array_split(P, 8)]); rc = rng.normal(size=(nc, 3)); K = 9
    up = np.array([0, 0, 1.]); side_x = c_.get('side', .42); d = nor(nor(np.array([side_x, .90, .10]))[None] * top[:, None] + nor(np.c_[sidex * .10, .55 + 0 * P[:, 0], -.75 + 0 * P[:, 0]]) * (1 - top[:, None]) + rc[qual] * .20 * bg + rng.normal(size=P.shape) * .07 * bg); u0 = nor(Nn * (.45 + .35 * top[:, None]) + up * (.75 * top + .55 * front)[:, None] + d * (.9 - .5 * top[:, None])); X = np.empty((len(P), K, 3)); X[:, 0] = P - Nn * .001
    for j in range(1, K): s = (j - .5) / (K - 1); w = np.clip(s * 1.25, 0, 1) ** .9; X[:, j] = X[:, j - 1] + nor(u0 * (1 - w) + d * w + np.array([0, 0, -.35]) * s ** 2) * (comp / (K - 1))[:, None]
    s = np.linspace(0, 1, K)[None, :, None]; X = X + (X[cen][qual] + (P - P[cen][qual])[:, None, :] * .35 - X) * (s ** 1.5) * .62 * (top[:, None, None] * .6 + .4); X[:, 1:] = push(X[:, 1:], .0016); strands(ID + '_hair', U, X, .000105 * (17000 / max(6000, len(P))) ** .5, mc)
    for l in (-1, 1):
        P, U, Nn = sampling(620, 'eyebrow', lambda p: (p[:, 1] < -.05) & (p[:, 0] * l > .004)); a = sm(.010, .040, np.abs(P[:, 0])); d = nor(np.c_[l * (.72 + .28 * a), .30 * a, .52 - .80 * a] + rng.normal(size=P.shape) * .07); t0 = nor(d + Nn * .25); c = .0060 * rng.uniform(.7, 1.1, len(P)); X = np.stack([P + (t0 * v + (d - t0) * v * v * .6) * c[:, None] for v in np.linspace(0, 1, 6)], 1); X[:, 1:] = push(X[:, 1:], .0006); strands(f'{ID}_eyebrow_{"L" if l > 0 else "R"}', U, X, .000070, mp)
    ba = F.get('beard')
    if ba and ba.get('strands'):
        P, U, Nn = sampling(ba['strands'], 'beard', lambda p: (p[:, 1] < -.0) & (p[:, 2] < 1.70), .3); d = nor(np.array([0, -.15, -1.]) + Nn * .5 + rng.normal(size=P.shape) * .28); c = ba.get('length', .002) * rng.uniform(.5, 1.3, len(P)); X = np.stack([P + d * v * c[:, None] for v in np.linspace(0, 1, 4)], 1); strands(ID + '_beard', U, X, .000060, mc, .5)
    found = []; tot = [i for i in range(len(tr)) if seed[i]]
    for o in OL:
        c = np.array(o.location); r = o['radius']; eye = lambda x, z: c[1] - math.sqrt(max(0, r * r - (x - c[0]) ** 2 - (z - c[2]) ** 2))
        for side, n in (('up', 150), ('low', 60)):
            R_ = []
            for x in np.linspace(c[0] - r * 1.05, c[0] + r * 1.05, n):
                for z in np.linspace(0, r * .95, 60) * (1 if side == 'up' else -1):
                    q = bv.ray_cast(Vector((x, -.3, c[2] - .001 + z)), Vector((0, 1, 0)))
                    if q[0] is not None and q[0].y < eye(x, c[2] - .001 + z) + .0004:
                        if abs(z) > .0008: R_.append((q[0], q[2]))
                        break
            if not R_: print('eyelash without an edge', o.name, side); continue
            P = np.repeat(np.array([p for p, _ in R_]), 2, 0); idx = np.array([tot[i] for _, i in R_]).repeat(2); a, b_, cc = co[tr[idx, 0]], co[tr[idx, 1]], co[tr[idx, 2]]; v0, v1, v2 = b_ - a, cc - a, P - a; d00, d01, d11, d20, d21 = [(p * q).sum(1) for p, q in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))]; since = d00 * d11 - d01 ** 2; w1 = (d11 * d20 - d01 * d21) / since; w2 = (d00 * d21 - d01 * d20) / since; U = uv[tl[idx, 0]] * (1 - w1 - w2)[:, None] + uv[tl[idx, 1]] * w1[:, None] + uv[tl[idx, 2]] * w2[:, None]
            h = (P[:, 0] - c[0]) / r; sg = 1 if side == 'up' else -1; L = (.0075 if sg > 0 else .0036) * rng.uniform(.7, 1.1, len(P)) * (1 - .25 * np.abs(h)); d0 = nor(np.c_[h * .55, -np.ones(len(P)), np.full(len(P), -.12 * sg)] + rng.normal(size=P.shape) * .08); d1 = nor(np.c_[h * .8, -.45 * np.ones(len(P)), np.full(len(P), .95 * sg)] + rng.normal(size=P.shape) * .08); X = np.stack([P + (d0 * v * (1 - v * .5) + d1 * v * v * .5) * L[:, None] for v in np.linspace(0, 1, 6)], 1); strands(f'{ID}_eyelash_{side}_{o.name[-1]}', U, X, .00006, mp, .15)
    if F.get('waistband'): per_inside(arm, body, ID, F['waistband'], F['clothing']['trousers'])
    if F.get('suspenders'): ribbons(arm, body, ID, F['suspenders'], low=F['waistband'] - .012 if F.get('waistband') else .925)
    if F.get('hat'):  # loose piece: 'hat' is an empty that the scene attaches to the head or the hand
        import crowd as MU; top = F.get('top', 1.795); v = bpy.data.objects.new(ID + '_hat', None); bpy.context.collection.objects.link(v); v.location = (0, -.012, top - F.get('sinks', {'flat_cap': .072}.get(F['hat'][0], .070))); v.rotation_euler = (math.radians(6), 0, 0)
        for i, o in enumerate(MU.hat(*F['hat'], ID)): o.name = f'{ID}_hat{i}'; o.parent = v
    return arm
def copy_of_weights(since, stop):  # weight of the nearest vertex
    D = since.data; W = since.matrix_world; b = BVHTree.FromPolygons([W @ v.co for v in D.vertices], [tuple(p.vertices) for p in D.polygons]); names = {g.index: g.name for g in since.vertex_groups}; [stop.vertex_groups.new(name=n) for n in names.values() if n not in stop.vertex_groups]; MP = stop.matrix_world
    for v in stop.data.vertices:
        q, _, i, _ = b.find_nearest(MP @ v.co); vs = D.polygons[i].vertices; pw = np.array([1 / max((W @ D.vertices[j].co - q).length, 1e-5) ** 1.5 for j in vs]); pw /= pw.sum(); add_on = {}  # average of the face corners: the piece follows the fold
        for j, a in zip(vs, pw):
            for g in D.vertices[j].groups: add_on[g.group] = add_on.get(g.group, 0) + g.weight * a
        [stop.vertex_groups[names[g]].add([v.index], w, 'REPLACE') for g, w in add_on.items()]
def per_inside(arm, body, ID, zc, color, half=.024):  # shirt tucked into high-waisted trousers: whatever goes past the waistband becomes trousers and sticks to the hips; a belt hides the seam
    D = body.data; W = body.matrix_world; Wi = W.inverted(); co = np.array([W @ v.co for v in D.vertices]); uv = np.zeros(len(D.loops) * 2); D.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); cam, cal = [], []
    for p in D.polygons:
        u = uv[list(p.loop_indices)].mean(0); q = co[list(p.vertices)]; cx = np.abs(q[:, 0]).max()
        if u[0] >= .306 and cx < .30 and q[:, 2].min() > .84 and q[:, 2].mean() < zc: cam.append(p.index)
        elif u[0] < .306 and u[1] > .5 and q[:, 2].max() < 1.05: cal.append(p.index)
    m = body.data.materials[0].copy(); m.name = ID + '_cos'; D.materials.append(m); k_ = len(D.materials) - 1; lin = [((int(color[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(color[i:i + 2], 16) > 10 else int(color[i:i + 2], 16) / 255 / 12.92 for i in (1, 3, 5)]; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
    b.inputs['Base Color'].default_value = (*lin, 1)
    vs = set()
    for i in cam: D.polygons[i].material_index = k_; vs.update(D.polygons[i].vertices)
    print('WAISTBAND', ID, len(cam), 'shirt faces become trousers;', len(cal), 'from the trousers; top of the trousers', round(float(max(co[list(D.polygons[i].vertices), 2].max() for i in cal)), 3), 'hem', round(float(min(co[i, 2] for i in vs)), 3))
    bc = BVHTree.FromPolygons([Vector(v) for v in co], [tuple(D.polygons[i].vertices) for i in cal]); hem = min(co[i, 2] for i in vs); K = [k.data for k in D.shape_keys.key_blocks] if D.shape_keys else [D.vertices]
    for i in vs:
        g = float(sm(zc, hem + .02, co[i, 2])) if False else float(np.clip((zc - co[i, 2]) / max(zc - hem - .015, .01), 0, 1)); g = g * g * (3 - 2 * g); q, n, _, d = bc.find_nearest(Vector(co[i]))
        if g <= 0 or q is None or d > .07: continue
        dl = (np.array(q) - np.array(n) * .003 - co[i]) * g; dl = Wi.to_3x3() @ Vector(dl)
        for kb in K: kb[i].co = kb[i].co + dl
    D.update(); co = np.array([W @ v.co for v in (D.shape_keys.key_blocks[0].data if D.shape_keys else D.vertices)]); bv = BVHTree.FromPolygons([Vector(v) for v in co], [tuple(p.vertices) for p in D.polygons]); V, F_ = [], []; A = np.linspace(0, 2 * math.pi, 56, endpoint=False); H = np.linspace(-1, 1, 5)
    radius = np.zeros((len(A), len(H)))
    for i, a in enumerate(A):
        for j, h in enumerate(H): d = Vector((math.cos(a), math.sin(a), 0)); o = Vector((0, -.01, zc + h * half)); q = bv.ray_cast(o + d * .5, -d); radius[i, j] = (q[0] - o).length if q[0] is not None else .15
    for _ in range(3): radius = (np.roll(radius, 1, 0) + 2 * radius + np.roll(radius, -1, 0)) / 4 if _ else np.maximum(radius, (np.roll(radius, 1, 0) + np.roll(radius, -1, 0)) / 2)
    radius = radius + .0035
    V = [(math.cos(a) * radius[i, j], -.01 + math.sin(a) * radius[i, j], zc + h * half) for i, a in enumerate(A) for j, h in enumerate(H)]; n = len(H); F_ = [(i * n + j, ((i + 1) % len(A)) * n + j, ((i + 1) % len(A)) * n + j + 1, i * n + j + 1) for i in range(len(A)) for j in range(n - 1)]
    me = bpy.data.meshes.new(ID + '_belt'); me.from_pydata(V, [], F_); me.materials.append(MT.simples('belt_' + ID, color, .8, grain=.4, esc=300)); me.polygons.foreach_set('use_smooth', [True] * len(F_)); o = bpy.data.objects.new(ID + '_belt', me); bpy.context.collection.objects.link(o); copy_of_weights(body, o); me.transform(arm.matrix_world.inverted()); o.parent = arm; k = o.modifiers.new('a', 'ARMATURE'); k.object = arm; s = o.modifiers.new('e', 'SOLIDIFY'); s.thickness = .3; s.offset = 0; return o
def ribbons(arm, body, ID, color, wid=.030, slack=.0045, low=.925):  # suspenders glued to the shirt, from the waist, over the shoulder, to the back of the waist
    W = body.matrix_world; D = body.data; b = BVHTree.FromPolygons([W @ v.co for v in D.vertices], [tuple(p.vertices) for p in D.polygons]); m = MT.simples('leather_' + ID, color, .55, grain=.4, esc=300); V, F_ = [], []; zc = 1.34; esp = [(-1, z) for z in np.linspace(low, zc, 20)] + [(None, a) for a in np.linspace(0, math.pi, 26)[1:-1]] + [(1, z) for z in np.linspace(zc, low, 20)]
    for l in (-1, 1):
        P, Nn = [], []
        for k, (s, a) in enumerate(esp):
            u = k / (len(esp) - 1); x = l * (.082 + .018 * math.sin(math.pi * min(1, u * 2)) - .055 * max(0, u - .55) / .45); q = None
            o, d = (Vector((x, s * .6, a)), Vector((0, -s, 0))) if s else (Vector((x, -.6 * math.cos(a), zc + .6 * math.sin(a))), Vector((0, math.cos(a), -math.sin(a)))); q = b.ray_cast(o, d)
            if q[0] is not None: P.append(np.array(q[0])); Nn.append(np.array(q[1]))
        P, Nn = np.array(P), np.array(Nn); f = lambda A: np.array([np.average(A[max(0, i - 2):i + 3], axis=0, weights=[1, 2, 3, 2, 1][max(0, 2 - i):5 - max(0, i + 3 - len(A))]) for i in range(len(A))]); Nn = nor(f(Nn)); P = np.maximum(((f(P) - P) * Nn).sum(1), 0)[:, None] * Nn + P; start = len(V)
        t = nor(np.gradient(P, axis=0)); side = nor(np.cross(t, Nn)); [V.append(P[i] + side[i] * wid * h + Nn[i] * slack * (1 if abs(h) < .5 else .3)) for i in range(len(P)) for h in (-.5, -.25, 0, .25, .5)]; F_ += [(start + i * 5 + j, start + i * 5 + j + 1, start + i * 5 + j + 6, start + i * 5 + j + 5) for i in range(len(P) - 1) for j in range(4)]
    me = bpy.data.meshes.new(ID + '_suspenders'); me.from_pydata(V, [], F_); me.materials.append(m); me.polygons.foreach_set('use_smooth', [True] * len(F_)); o = bpy.data.objects.new(ID + '_suspenders', me); bpy.context.collection.objects.link(o); copy_of_weights(body, o); Mi = arm.matrix_world.inverted(); me.transform(Mi); o.parent = arm; k = o.modifiers.new('a', 'ARMATURE'); k.object = arm; s = o.modifiers.new('e', 'SOLIDIFY'); s.thickness = .3; s.offset = 0; return o
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); build(a[1], json.load(open(a[0], encoding='utf-8'))[a[1]], a[2]); __import__('store').store(a[3]); print('SAVED', a[3])
