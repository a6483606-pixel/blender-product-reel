# The avenue outside: wet road, buildings, skyscrapers, leafy trees, traffic. exec'd inside scene.py. 1 unit = 1 cm, road surface z = GZ
import numpy as np
GZ = -94.0; RS = random.Random(7)
street = link(bpy.data.objects.new('Street', None))
class Geo:
    """collects boxes / prisms / raw faces per material and turns them into one mesh"""
    def __init__(s): s.v = []; s.loops = []; s.cnt = []; s.mi = []; s.mats = []; s.n = 0
    def slot(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def raw(s, m, V, F):
        k = s.slot(m); s.v.extend(V)
        for f in F: s.loops.extend(s.n+i for i in f); s.cnt.append(len(f)); s.mi.append(k)
        s.n += len(V)
    def box(s, m, x0, x1, y0, y1, z0, z1):
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        s.raw(m, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    def prism(s, m, P, z0, z1, P2=None, cap=True):
        n = len(P); P2 = P2 or P; s.raw(m, [(x, y, z0) for x, y in P]+[(x, y, z1) for x, y in P2], [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]+([tuple(range(n, 2*n))] if cap else []))
    def make(s, name, parent=street, loc=(0, 0, 0), smooth=False):
        me = bpy.data.meshes.new(name); me.vertices.add(s.n); me.vertices.foreach_set('co', np.asarray(s.v, np.float32).ravel()); me.loops.add(len(s.loops)); me.loops.foreach_set('vertex_index', np.asarray(s.loops, np.int32))
        c = np.asarray(s.cnt, np.int32); me.polygons.add(len(c)); me.polygons.foreach_set('loop_start', np.concatenate(([0], np.cumsum(c)[:-1])).astype(np.int32))
        for m in s.mats: me.materials.append(m)
        me.polygons.foreach_set('material_index', np.asarray(s.mi, np.int32)); me.update(calc_edges=True); me.validate()
        if smooth: me.shade_smooth()
        else: me.shade_flat()
        o = link(bpy.data.objects.new(name, me), parent); o.location = loc; return o
def nodes_of(m): return m.node_tree.nodes, m.node_tree.links
def N_(m, kind, **kw):
    n = m.node_tree.nodes.new(kind)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def mathn(m, op, *a, clamp=False):
    n = N_(m, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, q in enumerate(a):
        if isinstance(q, (int, float)): n.inputs[i].default_value = q
        else: m.node_tree.links.new(q, n.inputs[i])
    return n.outputs[0]

# ===== materials =====
asph = mat('Asphalt', (.085, .085, .09), .7); tx(asph, [('asphalt', 150, .55)], gain=1.5, ramt=.5, rmid=.7, ao=0)
SPOT = (118, 560, 215, 330, .24)      # x, y, half width, half length, strength: the big puddle in the opening shot
def wet(m, dark=.42, amount=0.0, size=.0016, spot=SPOT):
    """rain-soaked surface: a water film (clear coat) that is mirror-flat in the puddles"""
    N, L = nodes_of(m); b = bsdf(m); tc = N_(m, 'ShaderNodeTexCoord'); n = N_(m, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = size; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .55
    mp = N_(m, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.7, .55, 1); L.new(tc.outputs['Object'], mp.inputs[0]); L.new(mp.outputs[0], n.inputs['Vector'])
    p = N_(m, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); p.inputs['From Min'].default_value = .47-amount; p.inputs['From Max'].default_value = .57-amount; sx = N_(m, 'ShaderNodeVectorMath', operation='SUBTRACT'); sx.inputs[1].default_value = (spot[0], spot[1], 0); L.new(tc.outputs['Object'], sx.inputs[0]); dv = N_(m, 'ShaderNodeVectorMath', operation='MULTIPLY'); dv.inputs[1].default_value = (1/spot[2], 1/spot[3], 0); L.new(sx.outputs[0], dv.inputs[0]); ln = N_(m, 'ShaderNodeVectorMath', operation='LENGTH'); L.new(dv.outputs[0], ln.inputs[0])
    hump = mathn(m, 'MULTIPLY', mathn(m, 'SUBTRACT', 1, ln.outputs['Value'], clamp=True), spot[4]*1.6); L.new(mathn(m, 'ADD', n.outputs[0], mathn(m, 'MINIMUM', hump, spot[4])), p.inputs['Value']); pud = p.outputs[0]
    c = b.inputs['Base Color'].links[0].from_socket; v = N_(m, 'ShaderNodeVectorMath', operation='SCALE'); L.new(c, v.inputs[0]); L.new(mathn(m, 'MULTIPLY_ADD', pud, dark-.72, .72), v.inputs['Scale']); L.new(v.outputs[0], b.inputs['Base Color'])
    r = b.inputs['Roughness'].links[0].from_socket; L.new(mathn(m, 'MULTIPLY_ADD', pud, .5, mathn(m, 'MULTIPLY', r, .8), clamp=True), b.inputs['Roughness'])
    L.new(mathn(m, 'MULTIPLY_ADD', pud, .75, .25), b.inputs['Coat Weight']); L.new(mathn(m, 'MULTIPLY_ADD', pud, -.215, .225), b.inputs['Coat Roughness']); b.inputs['Coat IOR'].default_value = 1.33
    rp = N_(m, 'ShaderNodeTexNoise'); rp.inputs['Scale'].default_value = .06; rp.inputs['Detail'].default_value = 2; L.new(tc.outputs['Object'], rp.inputs['Vector']); bp = N_(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = .02; bp.inputs['Distance'].default_value = 1; L.new(rp.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Coat Normal'])
    nl = b.inputs['Normal'].links[0].from_socket; g = N_(m, 'ShaderNodeNewGeometry'); mx = N_(m, 'ShaderNodeMix', data_type='VECTOR'); L.new(mathn(m, 'MULTIPLY', pud, .95), mx.inputs[0]); L.new(nl, mx.inputs[4]); L.new(g.outputs['Normal'], mx.inputs[5]); L.new(mx.outputs[1], b.inputs['Normal'])
wet(asph, .30, .035, .0042)
paint = mat('Paint', (.80, .80, .77), .6); tx(paint, [('asphalt', 260, .5)], col=.4, gain=1.35, ramt=.3, rmid=.7, ao=0); wet(paint, .7)
yel = mat('PaintYellow', (.80, .48, .03), .6); tx(yel, [('plaster', 260, 1.0)], ao=0)
pav = mat('Pavers', (.42, .33, .27), .75); tx(pav, [('pavers', 320, 1.0)], gain=1.25, ramt=.3, ao=0); wet(pav, .55, -.03)
conc = mat('Concrete', (.48, .46, .43), .8); tx(conc, [('plaster', 420, 1.0)], ramt=0, ao=0)
grass = mat('Hedge', (.05, .11, .025), .7)
WALLS = []
for i, c in enumerate(((.66, .58, .46), (.72, .69, .62), (.50, .30, .21), (.58, .60, .62), (.74, .60, .42), (.42, .46, .50))):
    m = mat(f'Wall{i}', c, .85); tx(m, [('plaster', 900, 1.0)], ramt=0, ao=0); WALLS.append(m)
def facade_glass(name, tint, pw=150, ph=380, blinds=.25, tilt=.012, rough=.03, ior=2.5, lit=.0):
    """curtain wall: every pane leans a hair differently and has its own blinds, like real towers"""
    m = mat(name, tint, rough); N, L = nodes_of(m); b = bsdf(m); b.inputs['IOR'].default_value = ior; tc = N_(m, 'ShaderNodeTexCoord')
    d = N_(m, 'ShaderNodeVectorMath', operation='DIVIDE'); d.inputs[1].default_value = (pw, pw, ph); L.new(tc.outputs['Object'], d.inputs[0]); a = N_(m, 'ShaderNodeVectorMath', operation='ADD'); a.inputs[1].default_value = (.37, .37, .01); L.new(d.outputs[0], a.inputs[0])
    fl = N_(m, 'ShaderNodeVectorMath', operation='FLOOR'); L.new(a.outputs[0], fl.inputs[0]); wn = N_(m, 'ShaderNodeTexWhiteNoise', noise_dimensions='3D'); L.new(fl.outputs[0], wn.inputs['Vector'])
    sb = N_(m, 'ShaderNodeVectorMath', operation='SUBTRACT'); sb.inputs[1].default_value = (.5,)*3; L.new(wn.outputs['Color'], sb.inputs[0]); sc_ = N_(m, 'ShaderNodeVectorMath', operation='SCALE'); sc_.inputs['Scale'].default_value = tilt*2; L.new(sb.outputs[0], sc_.inputs[0])
    g = N_(m, 'ShaderNodeNewGeometry'); ad = N_(m, 'ShaderNodeVectorMath', operation='ADD'); L.new(g.outputs['Normal'], ad.inputs[0]); L.new(sc_.outputs[0], ad.inputs[1]); nn = N_(m, 'ShaderNodeVectorMath', operation='NORMALIZE'); L.new(ad.outputs[0], nn.inputs[0]); L.new(nn.outputs[0], b.inputs['Normal'])
    k = mathn(m, 'LESS_THAN', wn.outputs['Value'], blinds); mx = N_(m, 'ShaderNodeMix', data_type='RGBA'); L.new(mathn(m, 'MULTIPLY', k, .55), mx.inputs[0]); mx.inputs[6].default_value = (*tint, 1); mx.inputs[7].default_value = (.36, .34, .30, 1); L.new(mx.outputs[2], b.inputs['Base Color'])
    if lit: b.inputs['Emission Color'].default_value = (1, .72, .42, 1); L.new(mathn(m, 'MULTIPLY', mathn(m, 'GREATER_THAN', wn.outputs['Value'], 1-lit), .9), b.inputs['Emission Strength'])
    return m
TG = [facade_glass('TowerBlue', (.018, .045, .075)), facade_glass('TowerGreen', (.02, .055, .05), 120, 400), facade_glass('TowerGrey', (.035, .04, .045), 180, 360, .35), facade_glass('TowerBronze', (.07, .045, .028), 150, 380, .2)]
wing = facade_glass('WindowGlass', (.02, .026, .03), 160, 330, .45, .01, .05, 1.6, .10)
fin = mat('TowerMetal', (.52, .54, .56), .35, metal=.8); whit = mat('TowerWhite', (.74, .74, .72), .6); dgry = mat('TowerDark', (.07, .075, .08), .5); pole = mat('PoleGrey', (.16, .17, .18), .45, metal=.6)

