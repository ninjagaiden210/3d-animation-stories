# Materials of the engine. 'Nodes' is a shortcut to build node trees.
import bpy
def lin(c):  # '#rrggbb' or linear (r, g, b)
    if isinstance(c, str): return tuple((v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in bytes.fromhex(c[1:])) + (1,)
    return (*c[:3], 1)
class Nodes:
    def __init__(s, nt): s.nt = nt; s.L = nt.links.new
    def new(s, kind, **k): n = s.nt.nodes.new('ShaderNode' + kind); [setattr(n, a, v) for a, v in k.items()]; return n
    def put(s, socket, v):
        if isinstance(v, bpy.types.NodeSocket): s.L(v, socket)
        elif v is not None: socket.default_value = v
        return socket
    def m(s, op, a, b=None, c=None, hold=False): n = s.new('Math', operation=op, use_clamp=hold); [s.put(n.inputs[i], v) for i, v in enumerate((a, b, c)) if v is not None]; return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'): n = s.new('Mix', data_type='RGBA', blend_type=mode); s.put(n.inputs[0], f); s.put(n.inputs[6], lin(a) if isinstance(a, (str, tuple)) else a); s.put(n.inputs[7], lin(b) if isinstance(b, (str, tuple)) else b); return n.outputs[2]
    def ramp(s, v, a, b, c=0., d=1.): n = s.new('MapRange', interpolation_type='SMOOTHSTEP'); s.put(n.inputs[0], v); n.inputs[1].default_value = a; n.inputs[2].default_value = b; n.inputs[3].default_value = c; n.inputs[4].default_value = d; return n.outputs[0]
    def value(s, name, v=0.): n = s.nt.nodes.get(name) or s.new('Value'); n.name = name; n.outputs[0].default_value = v; return n.outputs[0]
    def pos(s): return s.new('NewGeometry').outputs['Position']
    def obj(s): return s.new('TexCoord').outputs['Object']
    def attr(s, name, outlet='Vector'): n = s.new('Attribute'); n.attribute_name = name; return n.outputs[outlet]
    def scale(s, v, e): n = s.new('Mapping'); s.put(n.inputs[0], v); n.inputs['Scale'].default_value = (e, e, e) if isinstance(e, (int, float)) else e; return n.outputs[0]
    def noise(s, v, esc=5., det=4., rug=.55, dist=0.): n = s.new('TexNoise'); s.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det; n.inputs['Roughness'].default_value = rug; n.inputs['Distortion'].default_value = dist; return n.outputs[0]
    def voronoi(s, v, esc=5., mode='F1', outlet='Distance'): n = s.new('TexVoronoi', feature=mode); s.put(n.inputs['Vector'], v); n.inputs['Scale'].default_value = esc; return n.outputs[outlet]
    def bumps(s, h, strength=.5, dist=.01, before=None): n = s.new('Bump'); s.put(n.inputs['Strength'], strength); n.inputs['Distance'].default_value = dist; s.put(n.inputs['Height'], h); before is not None and s.L(before, n.inputs['Normal']); return n.outputs[0]
def new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); return m, Nodes(m.node_tree), b
def simples(name, color, rug=.6, metal=0., emi=0., grain=0., esc=60., sss=0., varnish=0., vary=0.):
    m, N, b = new(name); c = lin(color); b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal; b.inputs['Coat Weight'].default_value = varnish; b.inputs['Coat Roughness'].default_value = .15
    if emi: b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emi
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Scale'].default_value = .02
    if grain: n = N.noise(N.obj(), esc, 5); N.L(N.bumps(n, grain, .004), b.inputs['Normal'])
    if vary: n = N.noise(N.obj(), esc * .12, 4); N.L(N.mix(N.ramp(n, .3, .7), tuple(v * (1 - vary) for v in c[:3]), tuple(min(1, v * (1 + vary)) for v in c[:3])), b.inputs['Base Color'])
    return m
def emitter(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; n.nodes.clear(); e = n.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = lin(color); e.inputs[1].default_value = strength; o = n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(e.outputs[0], o.inputs[0]); return m
def dirty(mat, name_value='GRIME', color=(.075, .045, .026), esc=9.):  # mud and dust on top of any principled material, at the rest position
    N = Nodes(mat.node_tree); b = next(x for x in mat.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); v = N.scale(N.attr('rest_position'), .01); k = N.value(name_value, 0.); a = N.noise(v, esc, 6, .62, .6); f = N.noise(v, esc * 7, 4, .6); q = N.m('ADD', N.m('MULTIPLY', a, .8), N.m('MULTIPLY', f, .2)); lim = N.m('SUBTRACT', .74, N.m('MULTIPLY', k, .30)); w = N.m('MULTIPLY', N.m('SUBTRACT', q, lim), 9., hold=True); w = N.m('MULTIPLY', w, N.m('MULTIPLY', k, 1.6, hold=True)); s = b.inputs['Base Color']
    old = s.links[0].from_socket if s.links else None; c0 = tuple(s.default_value); N.L(N.mix(N.m('MULTIPLY', w, .82), old or c0, color), s); r = b.inputs['Roughness']; rv = r.links[0].from_socket if r.links else r.default_value; mr = N.new('Mix', data_type='FLOAT'); N.L(w, mr.inputs[0]); N.put(mr.inputs[2], rv); mr.inputs[3].default_value = .72; N.L(mr.outputs[0], r); return mat
