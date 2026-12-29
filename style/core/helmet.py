"""Old-style diver: copper helmet, breastplate, hose and canvas suit on top of an ordinary body."""
import bpy, math, numpy as np
import base as B, mesh as M, materials as MT, stage as PL, recorder as G, body as CO

def metal(name, bright, dark, green=.25, rug=.27):
    m, N, b = MT.new(name); p = N.obj(); g = N.noise(p, 9, 6, .65, .5); f = N.noise(p, 48, 5, .7); c = N.mix(N.ramp(g, .32, .66), dark, bright); c = N.mix(N.m('MULTIPLY', N.ramp(f, .60, .78), green), c, '#3f6156')
    N.L(c, b.inputs['Base Color']); b.inputs['Metallic'].default_value = 1.; N.L(N.m('ADD', rug, N.m('MULTIPLY', N.ramp(g, .62, .30), .24)), b.inputs['Roughness']); N.L(N.bumps(N.m('ADD', f, g), .22, .004), b.inputs['Normal']); return m

def ring(name, r, tube, mat, n=48, m_=12):
    a = np.linspace(0, 2 * math.pi, m_, endpoint=False); P = [(r + tube * math.cos(q), tube * math.sin(q)) for q in a]; return M.lathe(name, P + [P[0]], mat, n)

def becomes(o, d, p):
    """takes an object made around the z axis and points it in direction d, at point p"""
    from mathutils import Vector
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(d).to_track_quat('Z', 'Y'); o.location = p; return o

def helmet():
    """origin at the base of the neck, front = -y. Returns an empty with everything inside"""
    copper = metal('copper', '#c98352', '#6e3d22'); brass = metal('brass', '#d8b060', '#7c5a26', .15, .24); vid = MT.simples('glass_helmet', '#04090a', .04, varnish=1.); L = []; R = .152; c = np.array([0, 0, .178])
    # dome: a slightly tall sphere, cut at the bottom
    q = np.linspace(-.92, math.pi / 2, 40); L.append(M.lathe('dome', [(R * math.cos(a) * 1.0, c[2] + R * 1.07 * math.sin(a)) for a in q], copper, 64)); L.append(M.lathe('neck', [(.093, .050), (.104, .046), (.118, .030), (.118, .012), (.128, .008), (.128, -.012), (.112, -.018)], brass, 64))
    # breastplate: lower at the front and back than at the shoulders
    a, v = np.meshgrid(np.linspace(0, 2 * math.pi, 72, endpoint=False), np.linspace(0, 1, 18), indexing='xy'); s_, c_ = np.sin(a), np.cos(a); lx, ly = .112 + .150 * v ** .85, .112 + .080 * v ** .7; falling = (.075 + .165 * abs(c_) ** 1.5) * v ** 1.3
    P = np.stack([lx * s_, -ly * c_, -.010 - falling], -1); o = M.grade('breastplate', P, copper, close_up=True); o.modifiers.new('e', 'SOLIDIFY').thickness = .006; L.append(o); b_ = P[-1]; L.append(M.pipe('edge', np.r_[b_, b_[:1]], .0085, brass, 8, False))
    for i in range(12):
        k = int((i + .5) / 12 * 72); p = P[-2, k]; n = B.nz(np.array([s_[0, k] * .5, -c_[0, k] * .8, .75])); L.append(becomes(M.lathe('nut', [(0, .022), (.0055, .021), (.0060, .012), (.0125, .011), (.0135, .001), (.0135, 0)], brass, 6, smooth=False), n, p))
    # windows: one in front, two at the sides and one on top, with rim, screws and grille
    for d, r, grade in (((0, -1, .02), .054, False), ((.93, -.36, .04), .043, True), ((-.93, -.36, .04), .043, True), ((0, -.62, .80), .037, True)):
        d = B.nz(np.array(d, float)); p = c + d * np.array([1, 1, 1.07]) * (R - .012); ex = [M.lathe('rim', [(r * 1.42, -.012), (r * 1.42, .020), (r * 1.33, .030), (r * 1.10, .034), (r * 1.0, .030), (r * .98, .014)], brass, 40), M.lathe('glass', [(r, .012), (r * .8, .0165), (r * .4, .019), (0, .020)], vid, 40)]
        if grade: ex += [M.pipe('bar', [(-r * 1.1, s * r * .38, .036), (0, s * r * .38, .046), (r * 1.1, s * r * .38, .036)], .0032, brass, 6) for s in (-1, 1)] + [M.pipe('bar', [(s * r * .38, -r * 1.1, .036), (s * r * .38, 0, .046), (s * r * .38, r * 1.1, .036)], .0032, brass, 6) for s in (-1, 1)]
        for i in range(8): g = i / 8 * 2 * math.pi + .39; ex.append(M.lathe('screw', [(0, .037), (.0042, .036), (.0048, .030)], brass, 6, (r * 1.21 * math.cos(g), r * 1.21 * math.sin(g), 0), False))
        j = M.merge('window', ex); L.append(becomes(j, d, p))
    # air inlet at the back, with the hose going over the shoulder
    bor = MT.simples('rubber', '#1b1715', .55, grain=.3, esc=120); L.append(M.pipe('elbow', [c + np.array(q) for q in ((.055, .125, .05), (.062, .168, .055), (.066, .190, .085), (.068, .195, .125))], .0165, brass, 14)); L.append(becomes(M.lathe('valve', [(0, .030), (.018, .028), (.020, .020), (.012, .016), (.012, 0)], brass, 20), B.nz(np.array([-.85, .15, -.42])), c + np.array([-.128, .022, -.075])))
    v = bpy.data.objects.new('helmet', None); PL.S().collection.objects.link(v)
    for o in L: o.parent = v
    v['hose'] = [float(k) for k in c + np.array([.068, .195, .125])]
    return v, L, bor

def canvas_since_dive():
    m, N, b = MT.new('canvas_dive'); p = N.scale(N.attr('rest_position'), .01); g = N.noise(p, 7, 6, .65, .5); f = N.noise(p, 34, 5, .7); tr = N.noise(p, 420, 2, .5); c = N.mix(N.ramp(g, .30, .70), '#5c4b33', '#9a835c'); c = N.mix(N.m('MULTIPLY', N.ramp(f, .56, .76), .5), c, '#2f2619')
    N.L(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; b.inputs['Specular IOR Level'].default_value = .4; N.L(N.bumps(N.m('ADD', N.m('ADD', N.m('MULTIPLY', g, 3.), f), N.m('MULTIPLY', tr, .12)), .8, .02), b.inputs['Normal']); return m

def dress(P, slack=.034):
    """turns a cast character into a diver. P = what stage.bring returned. Returns the helmet"""
    for k, o in P.items():
        if o.type in ('MESH', 'CURVES') and k not in ('body',): o.hide_render = o.hide_viewport = True
        if o.type == 'CURVES': bpy.data.objects.remove(o) if False else None
    c = P['body']; c.data.materials.clear(); m = canvas_since_dive(); c.data.materials.append(m); c.data.polygons.foreach_set('material_index', [0] * len(c.data.polygons)); d = c.modifiers.new('slack', 'DISPLACE'); d.strength = slack / abs(c.matrix_world.to_scale()[0]); d.mid_level = 0.; d.direction = 'NORMAL'
    v = c.vertex_groups.new(name='SLACK'); W = c.matrix_world.copy(); Wi = W.inverted(); names = {g.index: g.name for g in c.vertex_groups}  # the canvas goes under the breastplate and gets thinner at the hands
    for x in c.data.vertices:
        p = W @ x.co; finger = sum(g.weight for g in x.groups if any(k in names[g.group] for k in ('Hand', 'Finger'))); y = float(1 - B.sm(1.24, 1.34, p.z)) if abs(p.x) < .24 else 1.; v.add([x.index], max(0., y * (1 - .78 * min(finger, 1))), 'REPLACE')
        if p.z > 1.27 and abs(p.x) < .20: p.x *= .93; p.y *= .88; p.z -= .035; x.co = Wi @ p
    d.vertex_group = 'SLACK'
    return m
