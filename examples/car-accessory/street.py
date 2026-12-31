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

# ===== ground =====
cityg0 = mat('CityGround0', (.10, .10, .095), .95)
g = Geo(); KL, KR = -600, 1550; M0, M1 = 490, 640; Y0, Y1 = -3000, 160000
g.box(asph, KL, KR, Y0, Y1, GZ-20, GZ)
for x in (-235, 125, 945, 1245):
    for i in range(150): g.box(paint, x-6, x+6, 300+i*600, 600+i*600, GZ, GZ+.35)
for x in (KL+28, M0-28, M1+28, KR-28): g.box(paint, x-6, x+6, Y0, Y1, GZ, GZ+.35)
g.box(paint, KL+30, M0-30, 1040, 1080, GZ, GZ+.4)
for i in range(17): g.box(paint, KL+40+i*64, KL+76+i*64, 1140, 1500, GZ, GZ+.4)
for x0, x1 in ((KL-450, KL), (KR, KR+450)): g.box(pav, x0, x1, Y0, Y1, GZ-20, GZ+15)
g.box(conc, M0, M1, Y0, 1000, GZ, GZ+18); g.box(conc, M0, M1, 1600, Y1, GZ, GZ+18); g.box(grass, M0+22, M1-22, 1650, Y1, GZ, GZ+19)
g.box(cityg0, -400000, KL-450, Y0, 400000, GZ-30, GZ+14); g.box(cityg0, KR+450, 400000, Y0, 400000, GZ-30, GZ+14)
for x, s in ((KL, 1), (KR, -1), (M0, -1), (M1, 1)):       # painted kerbs, black and yellow
    for i in range(400):
        y = Y0+i*100
        if x in (M0, M1) and 1000 < y+50 < 1600: continue
        g.box(yel if i % 2 else dgry, x-4*s, x+14*s, y, y+98, GZ-5, GZ+17)
g.make('Ground')

# ===== street buildings, real recessed windows, balconies, shopfronts =====
SIGNS = ['CAFE 24', 'BOOKS', 'PHARMACY', 'SALON', 'BAKERY', 'OPTICIAN', 'STUDIO', 'SWEETS', 'TAILOR', 'HARDWARE', 'FLORIST', 'JUICE BAR']
SCOL = [mat(f'Sign{i}', c, .4, emit=.25) for i, c in enumerate(((.55, .03, .03), (.02, .16, .38), (.02, .28, .12), (.60, .26, .02), (.05, .05, .06)))]
signw = mat('SignText', (.95, .93, .88), .4, emit=.6); shut = mat('Shutter', (.33, .36, .38), .45, metal=.4); rail = mat('Rail', (.05, .05, .055), .4, metal=.5); acm = mat('ACunit', (.70, .70, .67), .5)
roofm = mat('RoofTop', (.17, .165, .155), .9); tx(roofm, [('plaster', 420, .6)], ao=0); solar = mat('Solar', (.012, .02, .05), .12, coat=1); cityg = cityg0
def block(x_face, side, y0, w, h, depth, wall, style, idx):
    """side=-1: building left of the road facing +x"""
    g = Geo(); s = -side; X = lambda d: x_face+s*d; fh = 340; nf = max(2, int(h//fh)); top = GZ+15+420+nf*fh; b0 = GZ+15; ybays = max(3, int(w//330)); bw = w/ybays
    D = X(-depth); g.box(wall, X(-60), D, y0, y0+w, b0, top)                      # core
    g.box(dgry, X(-58), X(-60.5), y0+10, y0+w-10, b0, b0+390)
    for k in range(ybays+1): yk = y0+k*bw; g.box(wall, X(-60), X(0), max(y0, yk-26), min(y0+w, yk+26), b0, top)
    for k in range(ybays):                                                         # shops
        a, b_ = y0+k*bw+30, y0+(k+1)*bw-30; r_ = RS.random()
        g.box(shut if r_ < .3 else wing, X(-40), X(-44), a, b_, b0+5, b0+285)
        if r_ >= .3:
            for q in (0, .5, 1): g.box(rail, X(-36), X(-40), a+(b_-a)*q-3, a+(b_-a)*q+3, b0, b0+285)
        g.box(RS.choice(SCOL), X(-6), X(8), a-18, b_+18, b0+300, b0+385)
        if RS.random() < .5: g.raw(RS.choice(SCOL), [(X(8), a-10, b0+296), (X(8), b_+10, b0+296), (X(120), b_+10, b0+245), (X(120), a-10, b0+245)], [(0, 1, 2, 3)])
    g.box(wall, X(-60), X(14), y0, y0+w, b0+392, b0+420)
    for f in range(nf):
        z = b0+420+f*fh; g.box(wall, X(-60), X(4 if style else 0), y0, y0+w, z+fh-44, z+fh)
        for k in range(ybays):
            a, b_ = y0+k*bw+26, y0+(k+1)*bw-26; sill = 0 if style == 1 else 90
            if sill: g.box(wall, X(-60), X(-2), a, b_, z, z+sill); g.box(whit, X(-20), X(6), a, b_, z+sill, z+sill+7)
            g.box(wing, X(-34), X(-38), a, b_, z+sill, z+fh-44)
            for q in ((0, 1/3, 2/3, 1) if style == 2 else (0, .5, 1)): g.box(whit if style != 2 else rail, X(-29), X(-35), a+(b_-a)*q-3.5, a+(b_-a)*q+3.5, z+sill, z+fh-44)
            g.box(whit if style != 2 else rail, X(-29), X(-35), a, b_, z+fh-110, z+fh-104)
            if style == 1 and (k+f+idx) % 3 != 2:                                  # balcony
                g.box(whit, X(0), X(115), a-14, b_+14, z-14, z); g.box(rail, X(110), X(114), a-14, b_+14, z+92, z+98)
                for q in range(int((b_-a+28)//17)): g.box(rail, X(111), X(113), a-14+q*17, a-12+q*17, z, z+94)
                for e in (a-14, b_+11): g.box(rail, X(0), X(112), e, e+3, z+92, z+97)
            elif RS.random() < .22: g.box(acm, X(2), X(38), a+20, a+110, z+24, z+82); g.box(dgry, X(38), X(39), a+36, a+82, z+30, z+76)
    g.box(whit, X(-70), X(18), y0-8, y0+w+8, top, top+18); g.box(wall, X(-14), X(4), y0, y0+w, top+18, top+95); g.box(wall, X(-200), X(-500), y0+w*.3, y0+w*.6, top, top+260)
    g.box(roofm, X(-16), X(-depth+30), y0+12, y0+w-12, top+18, top+21); g.box(wall, X(-depth+30), X(-depth), y0, y0+w, top+18, top+80)
    for yy in (y0, y0+w-14): g.box(wall, X(-14), X(-depth), yy, yy+14, top+18, top+80)
    for q in range(4): g.box(acm, X(-90-(q % 2)*150), X(-160-(q % 2)*150), y0+w*(.06+.055*q), y0+w*(.06+.055*q)+80, top+21, top+95)
    for q in range(3):
        for q2 in range(2): ys = y0+w*.62+q*w*.11; x_a, x_b = X(-640-q2*330), X(-920-q2*330); g.raw(solar, [(x_a, ys, top+50), (x_b, ys, top+50), (x_b, ys+w*.085, top+112), (x_a, ys+w*.085, top+112)], [(0, 1, 2, 3)])
    for q in range(2): g.box(dgry, X(-260-q*160), X(-370-q*160), y0+w*.7, y0+w*.7+110, top+60, top+210)     # water tanks
    g.make('Building')
    for k in range(ybays):
        if y0 < 12000: t_ = text('ShopSign', RS.choice(SIGNS), 52, (X(9.5), y0+(k+.5)*bw, b0+323), signw, street, 'bahnschrift.ttf', rot=(math.pi/2, 0, s*math.pi/2), ext=1.2)
y = 600; i = 0
while y < 42000:
    w = RS.uniform(1500, 2700); lim = 1700 if y < 7500 else min(3000, 1700+(y-7500)*.09)
    block(KL-450, -1, y, w-RS.choice((12, 12, 420)), RS.uniform(.62, 1)*lim, 1900, WALLS[(i*2+1) % 6], (1, 0, 2)[i % 3], i); y += w; i += 1
y = 900; i = 0
while y < 42000:
    w = RS.uniform(1600, 2900); block(KR+450, 1, y, w-RS.choice((12, 12, 380)), RS.uniform(1300, 2300)+y*.012, 2000, WALLS[(i*5+3) % 6], (2, 1, 0)[i % 3], i); y += w; i += 1

# ===== skyscrapers =====
def poly(kind, a, b, rot=0):
    if kind == 'rect': P = [(-a, -b), (a, -b), (a, b), (-a, b)]
    elif kind == 'cham': c = min(a, b)*.35; P = [(-a+c, -b), (a-c, -b), (a, -b+c), (a, b-c), (a-c, b), (-a+c, b), (-a, b-c), (-a, -b+c)]
    else: P = [(a*math.copysign(abs(math.cos(t))**.8, math.cos(t)), b*math.copysign(abs(math.sin(t))**.8, math.sin(t))) for t in [k/28*math.tau for k in range(28)]]
    c, s = math.cos(rot), math.sin(rot); return [(x*c-y*s, x*s+y*c) for x, y in P]
def tower(x, y, a, b, h, kind='rect', glass=0, frame=fin, fins=300, sets=((1, 1),), rot=0, crown='mast', bands=1, twist=0, belly=0):
    """sets: (fraction of height, footprint scale) from bottom to top"""
    g = Geo(); gl = TG[glass]; z0 = GZ; fh = 400; zf = 0
    sc_at = lambda z: next(s for f, s in sets if z <= f*h+1)
    P_at = lambda z, grow=0: poly(kind, a*sc_at(z)*(1+belly*math.sin(z/h*math.pi)-belly*.6*z/h)+grow, b*sc_at(z)*(1+belly*math.sin(z/h*math.pi)-belly*.6*z/h)+grow, rot+twist*z/h)
    nf = int(h//fh)
    for f in range(nf):
        z = f*fh; A = P_at(z+1); B = P_at(z+fh-1) if (twist or belly) else A
        g.prism(gl, A, z0+z, z0+z+fh, B, cap=(sc_at(z+fh+2) != sc_at(z+1)) if f < nf-1 else True)
        if f % bands == 0: g.prism(frame, P_at(z+1, 8), z0+z-10, z0+z+16)
        if f % 22 == 21: g.prism(dgry, P_at(z+1, 9), z0+z, z0+z+fh-60)              # plant floors
        if fins:
            n = len(A)
            for i in range(n):
                (x0, y0_), (x1, y1_) = A[i], A[(i+1) % n]; (u0, v0), (u1, v1) = B[i], B[(i+1) % n]; ln = math.hypot(x1-x0, y1_-y0_); m_ = max(1, round(ln/fins)); nx, ny = (y1_-y0_)/ln, -(x1-x0)/ln; tx_, ty = (x1-x0)/ln*4, (y1_-y0_)/ln*4
                for k in range(m_):
                    t = k/m_; px, py = x0+(x1-x0)*t, y0_+(y1_-y0_)*t; qx, qy = u0+(u1-u0)*t, v0+(v1-v0)*t; zz0, zz1 = z0+z, z0+z+fh; o_ = 13
                    g.raw(frame, [(px-tx_, py-ty, zz0), (px+nx*o_-tx_, py+ny*o_-ty, zz0), (px+nx*o_+tx_, py+ny*o_+ty, zz0), (px+tx_, py+ty, zz0), (qx-tx_, qy-ty, zz1), (qx+nx*o_-tx_, qy+ny*o_-ty, zz1), (qx+nx*o_+tx_, qy+ny*o_+ty, zz1), (qx+tx_, qy+ty, zz1)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)])
    H_ = z0+nf*fh; T_ = P_at(nf*fh-2)
    g.prism(frame, [(px*1.02, py*1.02) for px, py in T_], H_, H_+240, cap=False); g.prism(dgry, [(px*.6, py*.6) for px, py in T_], H_, H_+650)
    if crown == 'mast': g.prism(pole, poly('round', 90, 90), H_+650, H_+h*.07, poly('round', 60, 60)); g.prism(pole, poly('round', 40, 40), H_+h*.07, H_+h*.17, poly('round', 10, 10))
    elif crown == 'spire': g.prism(gl, [(px*.96, py*.96) for px, py in T_], H_, H_+h*.13, [(px*.12, py*.12) for px, py in T_]); g.prism(pole, poly('round', 60, 60), H_+h*.12, H_+h*.25, poly('round', 8, 8))
    elif crown == 'slant': g.raw(gl, [(px, py, H_) for px, py in T_]+[(px, py, H_+(px/a+1)*h*.05+30) for px, py in T_], [(i, (i+1) % len(T_), len(T_)+(i+1) % len(T_), len(T_)+i) for i in range(len(T_))]+[tuple(range(len(T_), 2*len(T_)))])
    return g.make('Skyscraper', loc=(x, y, 0))
M = 100
tower(-88*M, 330*M, 1500, 1500, 150*M, 'cham', 0, fin, 300, ((.62, 1), (.86, .8), (1, .6)), crown='mast')
tower(62*M, 300*M, 1500, 1700, 128*M, 'rect', 2, whit, 300, bands=1, crown='slant')
tower(120*M, 470*M, 1900, 1900, 225*M, 'round', 1, fin, 330, crown='spire', belly=.10)
tower(-150*M, 520*M, 1800, 2100, 235*M, 'rect', 3, dgry, 300, ((.4, 1), (.75, .84), (1, .66)), crown='mast')
tower(70*M, 640*M, 1700, 1700, 290*M, 'cham', 0, whit, 320, ((.55, 1), (.8, .82), (1, .62)), crown='spire')
tower(100*M, 390*M, 1500, 1500, 205*M, 'cham', 1, whit, 300, ((.6, 1), (.85, .82), (1, .62)), crown='spire')
tower(34*M, 600*M, 1700, 1700, 275*M, 'rect', 0, fin, 320, ((.5, 1), (.8, .84), (1, .64)), crown='mast')
tower(-66*M, 760*M, 1800, 1800, 238*M, 'rect', 1, fin, 330, crown='slant', twist=.9)
tower(205*M, 700*M, 2100, 1700, 270*M, 'rect', 2, fin, 300, crown='mast')
tower(-255*M, 800*M, 2100, 2100, 320*M, 'round', 0, whit, 350, crown='mast', belly=.06)
tower(28*M, 1080*M, 2100, 2100, 420*M, 'cham', 0, fin, 380, ((.4, 1), (.65, .84), (.85, .66), (1, .46)), crown='spire')
tower(-36*M, 1350*M, 2300, 2100, 300*M, 'rect', 3, whit, 380, ((.7, 1), (1, .75)), crown='mast')
for i in range(34):
    y = RS.uniform(620, 1900); x = RS.choice((-1, 1))*RS.uniform(.05, .5)*y; h = RS.uniform(.09, .24)*y
    if abs(x) < 45: x = math.copysign(45, x)
    tower(x*M, y*M, RS.uniform(1300, 2400), RS.uniform(1300, 2400), h*M, RS.choice(('rect', 'rect', 'cham', 'round')), RS.randrange(4), RS.choice((fin, whit, dgry)), 520, ((.7, 1), (1, RS.choice((1, .8, .66)))), RS.uniform(0, .6), RS.choice(('mast', 'slant', 'none')), 1)

# ===== trees: grown branch by branch, every leaf is its own little mesh =====
barkm = mat('Bark', (.20, .145, .10), .9); tx(barkm, [('bark', 90, 1.0)], gain=1.4, ramt=0, ao=0)
leafm = bpy.data.materials.new('Leaves'); leafm.use_nodes = True; N, L = nodes_of(leafm); b_ = bsdf(leafm); gi = N_(leafm, 'ShaderNodeNewGeometry'); oi = N_(leafm, 'ShaderNodeObjectInfo'); cr = N_(leafm, 'ShaderNodeValToRGB')
cr.color_ramp.elements[0].color = (.028, .075, .012, 1); cr.color_ramp.elements[1].color = (.13, .20, .028, 1); e_ = cr.color_ramp.elements.new(.6); e_.color = (.06, .13, .018, 1)
L.new(mathn(leafm, 'MULTIPLY_ADD', gi.outputs['Random Per Island'], .75, mathn(leafm, 'MULTIPLY', oi.outputs['Random'], .25)), cr.inputs[0]); L.new(cr.outputs[0], b_.inputs['Base Color']); b_.inputs['Roughness'].default_value = .38; b_.inputs['Specular IOR Level'].default_value = .5
tr_ = N_(leafm, 'ShaderNodeBsdfTranslucent'); hs = N_(leafm, 'ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = 2.6; hs.inputs['Saturation'].default_value = 1.1; hs.inputs['Hue'].default_value = .485; L.new(cr.outputs[0], hs.inputs['Color']); L.new(hs.outputs[0], tr_.inputs[0]); ms = N_(leafm, 'ShaderNodeMixShader'); ms.inputs[0].default_value = .45
L.new(b_.outputs[0], ms.inputs[1]); L.new(tr_.outputs[0], ms.inputs[2]); L.new(ms.outputs[0], next(n for n in N if n.type == 'OUTPUT_MATERIAL').inputs[0])
def grow_tree(seed, H=820, spread=1.0, nleaf=34000, lsize=15):
    R = random.Random(seed); nr = np.random.default_rng(seed); g = Geo(); tips = []
    def tube_(p, q, r0, r1, k=8):
        d = (q-p).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); V = [tuple(c+(u*math.cos(t)+v*math.sin(t))*r) for c, r in ((p, r0), (q, r1)) for t in [i/k*math.tau for i in range(k)]]; g.raw(barkm, V, [(i, (i+1) % k, k+(i+1) % k, k+i) for i in range(k)])
    def grow(p, d, ln, r, lev):
        n = 4 if lev < 2 else 3; r1 = r*.72
        for i in range(n):
            d = (d+Vector((R.gauss(0, .13), R.gauss(0, .13), R.gauss(.03, .07)))).normalized(); q = p+d*ln/n; ra, rb = r+(r1-r)*i/n, r+(r1-r)*(i+1)/n; tube_(p, q, ra, rb, 10 if lev == 0 else 7 if lev < 3 else 4); p = q
            if lev >= 2: tips.append((p, 26+R.random()*22))
        if lev == 4: tips.append((p, 52)); return
        for k in range((4, 3, 3, 3)[lev]):
            az = k*2.4+R.uniform(-.5, .5); tl_ = R.uniform(.45, .85)*(1.05 if lev == 0 else 1); u = d.orthogonal().normalized(); v = d.cross(u); nd = (d*math.cos(tl_)+(u*math.cos(az)+v*math.sin(az))*math.sin(tl_)*spread+Vector((0, 0, .12))).normalized(); grow(p, nd, ln*R.uniform(.62, .80), r1*.70, lev+1)
    grow(Vector((0, 0, -8)), Vector((0, 0, 1)), H*.36, H*.022, 0)
    T = np.array([(*p, s) for p, s in tips]); w = T[:, 3]**1.5; pick = nr.choice(len(T), nleaf, p=w/w.sum()); C = T[pick, :3]+nr.normal(size=(nleaf, 3))*T[pick, 3:4]*np.array([.72, .72, .52]); C[:, 2] = np.maximum(C[:, 2], H*.30)
    A = nr.normal(size=(nleaf, 3)); A[:, 2] -= .5; A /= np.linalg.norm(A, axis=1, keepdims=True); B = np.cross(A, nr.normal(size=(nleaf, 3))+np.array([0, 0, 1.2])); B /= np.linalg.norm(B, axis=1, keepdims=True); K = np.cross(A, B); s = (lsize*nr.uniform(.65, 1.25, nleaf))[:, None]
    V = np.stack([C-A*s*.5, C-A*s*.12+B*s*.27+K*s*.09, C+A*s*.5, C-A*s*.12-B*s*.27+K*s*.09], 1).reshape(-1, 3); n0 = g.n; k = g.slot(leafm); g.v.extend(map(tuple, V)); idx = np.arange(nleaf*4).reshape(-1, 4)+n0; F = np.stack([idx[:, 0], idx[:, 1], idx[:, 2], idx[:, 0], idx[:, 2], idx[:, 3]], 1).ravel(); g.loops.extend(F.tolist()); g.cnt.extend([3]*(2*nleaf)); g.mi.extend([k]*(2*nleaf)); g.n += len(V)
    o = g.make(f'Tree{seed}', smooth=False); return o.data, o
TREES = [grow_tree(s, H, sp) for s, H, sp in ((3, 860, 1.0), (11, 760, 1.15), (19, 940, .95), (27, 700, 1.1))]
for _, o in TREES: bpy.data.objects.remove(o)
def plant(x, y, sc_=None, k=None):
    o = link(bpy.data.objects.new('Tree', (TREES[RS.randrange(4)] if k is None else TREES[k])[0]), street); o.location = (x+RS.uniform(-25, 25), y+RS.uniform(-70, 70), GZ+15); o.rotation_euler = (0, 0, RS.uniform(0, 6.28)); s = sc_ or RS.uniform(.85, 1.15); o.scale = (s, s, s*RS.uniform(.94, 1.08))
for i in range(26): plant(KL-150, 1750+i*880)
for i in range(24): plant(KR+140, 2500+i*930)
for i in range(22): plant((M0+M1)/2, 2300+i*1100, RS.uniform(.55, .68))
g = Geo()
for x, y0_, n in ((KL-150, 1750, 26), (KR+140, 2500, 24)):
    for i in range(n): yy = y0_+i*(880 if x < 0 else 930); g.box(dgry, x-75, x+75, yy-75, yy+75, GZ+15, GZ+18)
for i in range(16):                                                               # street lamps in the median
    x, yy = (M0+M1)/2, 1750+i*2200; g.prism(pole, [(x+px, yy+py) for px, py in poly('round', 11, 11)], GZ, GZ+950, [(x+px*.55, yy+py*.55) for px, py in poly('round', 11, 11)])
    for s in (-1, 1): g.raw(pole, [(x, yy-5, GZ+900), (x, yy+5, GZ+900), (x+s*230, yy+5, GZ+975), (x+s*230, yy-5, GZ+975), (x, yy-5, GZ+910), (x, yy+5, GZ+910), (x+s*230, yy+5, GZ+983), (x+s*230, yy-5, GZ+983)], [(0, 1, 2, 3), (4, 5, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]); g.box(whit, x+s*215, x+s*300, yy-14, yy+14, GZ+973, GZ+985)
for x in (KL-24, KR+24):
    for i in range(90): g.prism(pole, [(x+px, 1600+i*150+py) for px, py in poly('round', 5, 5)], GZ+15, GZ+105)
    for z in (50, 100): g.box(pole, x-2, x+2, 1600, 1600+89*150, GZ+z, GZ+z+4)
g.make('StreetFurniture')

# ===== traffic light =====
tl = link(bpy.data.objects.new('TrafficLight', None), street); tl.location = (40, 1150, 265)
box('TLbox', (78, 34, 212), (0, 0, 0), blk, 9, parent=tl); box('TLback', (104, 3, 238), (0, 6, 0), dgry, 8, parent=tl); tube('TLarm', [(0, 20, 60), (180, 20, 74), (525, 20, 84)], 8, pole, parent=tl); tube('TLpole', [(525, 20, 130), (525, 20, GZ-265)], 13, pole, parent=tl)
tred = mat('TLred', (1, .006, .003), .4, emit=7); tgrn = mat('TLgreen', (0, .85, .07), .4, emit=0); lampbase(tred, (.06, .01, .01)); lampbase(tgrn, (.01, .05, .02)); tamb = mat('TLoff', (.12, .07, .01), .4)
for z, m in ((64, tred), (0, tamb), (-64, tgrn)):
    disc('TLlamp', 27, -20, 0, m, (0, 0, z), tl, 3)
    a_ = [math.radians(q) for q in range(-20, 201, 10)]; v_ = [((30*math.cos(q)), y_, z+30*math.sin(q)) for y_ in (-17, -52) for q in a_]; n_ = len(a_); vo = mesh('TLvisor', v_, [(i, i+1, n_+i+1, n_+i) for i in range(n_-1)], blk, 40, tl); md = vo.modifiers.new('s', 'SOLIDIFY'); md.thickness = 1.5

# ===== vehicles =====
tail = mat('Tail', (1, .008, .004), .4, emit=5); lampbase(tail, (.18, .01, .01)); tail2 = mat('Tail2', (1, .008, .004), .4, emit=1.5); lampbase(tail2, (.18, .01, .01)); head2 = mat('Head2', (1, .95, .85), .3, emit=9)
glass = mat('CarGlass', (.012, .015, .018), .03, coat=1); tyre = mat('Tyre', (.018, .018, .018), .8); alloy = mat('Alloy', (.55, .56, .58), .25, metal=1); plate_ = mat('Plate', (.82, .82, .78), .4); clad = mat('Cladding', (.022, .022, .024), .6)
def carpaint(n, c, metal=.4):
    m = mat(n, c, .32, metal=metal, coat=1); bsdf(m).inputs['Coat Roughness'].default_value = .02; return m
PAINTS = [carpaint('PaintWhite', (.78, .78, .76), .0), carpaint('PaintSilver', (.50, .52, .54), .8), carpaint('PaintRed', (.38, .012, .012)), carpaint('PaintBlue', (.015, .05, .17), .5), carpaint('PaintGrey', (.10, .105, .11), .7), carpaint('PaintBlack', (.012, .012, .014), .3)]
def rxy(w, l, r, yc, n=6): return [(x, y+yc) for x, y in rr(w, l, r, n)]
def vehicle(name, p, tl_, loc, rot=0, parent=None, W=1.0, HH=1.0):
    e = link(bpy.data.objects.new(name, None), parent); e.location = loc; e.rotation_euler = (0, 0, rot); n = 6; k = 4*(n+1); g = Geo()
    R_b = [(160, 398, 34, 21, 215), (176, 422, 42, 28, 215), (184, 432, 44, 42, 215), (186, 434, 44, 50, 215), (187, 435, 44, 68, 215), (185, 432, 42, 84, 215), (180, 424, 40, 94, 214), (170, 408, 38, 99, 212)]
    R_g = [(168, 296, 24, 97, 153), (161, 268, 26, 116, 146), (150, 232, 28, 136, 137), (142, 208, 28, 150, 130)]; R_r = [(142, 208, 28, 150, 130), (136, 200, 30, 157, 129), (120, 180, 32, 162, 128), (80, 130, 30, 164, 128)]
    def stack(R_, fm, cap=False):
        V = [(x*W, y, z*(HH if z > 97 else 1)+(0)) for w_, l_, r_, z, yc in R_ for x, y in rxy(w_, l_, r_, yc)]
        for j in range(len(R_)-1):
            for i in range(k): m_ = fm(i, j); g.raw(m_, [V[j*k+i], V[j*k+(i+1) % k], V[(j+1)*k+(i+1) % k], V[(j+1)*k+i]], [(0, 1, 2, 3)])
        if cap: g.raw(fm(0, 0), V[-k:], [tuple(range(k))])
    stack(R_b, lambda i, j: clad if j < 3 else p, True); stack(R_g, lambda i, j: glass if i % (n+1) == n else (clad if (i//(n+1)) in (0, 1) else p)); stack(R_r, lambda i, j: p, True)
    o = g.make(name+'Body', e); bm_ = bmesh.new(); bm_.from_mesh(o.data); bmesh.ops.remove_doubles(bm_, verts=bm_.verts, dist=.01); bm_.to_mesh(o.data); bm_.free(); o.data.shade_smooth(); md = o.modifiers.new('w', 'EDGE_SPLIT'); md.split_angle = math.radians(40)
    for s in (-1, 1):
        for y in (78, 350):
            lathe(name+'Arch', [(39, 0), (39, 1.2), (33, 1.2)], clad, e, (s*92*W-(s < 0)*0, y, 34)).rotation_euler = (0, s*math.pi/2, 0)
            w_ = lathe(name+'Tyre', [(20, -22), (32, -22), (34, -19), (34, -2), (32.5, 1), (24, 1.6), (22.5, -.4)], tyre, e, (s*94.6*W, y, 34)); w_.rotation_euler = (0, s*math.pi/2, 0); rm = lathe(name+'Rim', [(22.6, 1.0), (21.5, .5), (20, -.2), (.5, -.2)], alloy, e, (s*94.6*W, y, 34)); rm.rotation_euler = (0, s*math.pi/2, 0)
            for q in range(5): a5 = q*math.tau/5; box(name+'Spoke', (4.6, 21, 1.8), (math.sin(a5)*-10.5, math.cos(a5)*10.5, .3), alloy, .8, rm, rot=(0, 0, a5))
            disc_ = lathe(name+'Disc', [(19.8, -.1), (.5, 0)], clad, rm)
        box(name+'Tail', (30, 9, 9), (s*70*W, 1.5, 85), tl_, 2.5, e); box(name+'TailV', (8, 9, 24), (s*82*W, 3.5, 77), tl_, 2.5, e, rot=(0, 0, s*.35)); box(name+'Refl', (22, 2, 4), (s*64*W, -1.6, 40), tl_ if False else SCOL[0], .8, e)
        box(name+'Head', (34, 10, 11), (s*66*W, 429, 76), head2 if rot else clad, 3, e); box(name+'Mirror', (20, 11, 14), (s*101*W, 268, 104), p, 4, e); box(name+'Bpil', (2, 9, 48), (s*77.5*W, 150, 124*HH), clad, .5, e, rot=(0, -s*.22, 0))
    box(name+'LedBar', (112*W, 3, 2.2), (0, -1.4, 87), tl_, .8, e); box(name+'Garnish', (120*W, 3, 7), (0, -1.0, 80), clad, 1, e); box(name+'Plate', (48, 1.6, 12), (0, -3.4, 66), plate_, .6, e); text(name+'Num', 'DEMO 02', 9.5, (0, -4.6, 62.6), ink, e, 'bahnschrift.ttf')
    box(name+'Bump', (168*W, 9, 18), (0, .5, 38), clad, 4, e); box(name+'Skid', (92*W, 5, 9), (0, -3.2, 30), alloy, 2, e); box(name+'Spoiler', (124*W, 26, 4), (0, 22, 157*HH), p, 1.6, e, rot=(.12, 0, 0)); box(name+'Brake3', (34, 2, 1.8), (0, 9.5, 155.4*HH), tl_, .4, e); tube(name+'Wiper', [(4, 7.5, 103), (-34, 9.5, 110)], .8, clad, parent=e); tube(name+'Ant', [(0, 60, 163*HH), (0, 48, 176*HH)], .7, clad, parent=e)
    for s in (-1, 1): tube(name+'Rack', [(s*60*W, 60, 164*HH), (s*62*W, 90, 167*HH), (s*62*W, 190, 167*HH), (s*58*W, 215, 163*HH)], 1.5, alloy, parent=e)
    return e
car = vehicle('CarAhead', PAINTS[0], tail, (-52, 640, GZ), W=1.0, HH=1.03)
vehicle('CarB', PAINTS[3], tail2, (-415, 1640, GZ), parent=street); vehicle('CarC', PAINTS[2], tail2, (310, 760, GZ), parent=street, W=.95, HH=.94); vehicle('CarD', PAINTS[1], tail2, (300, 2350, GZ), parent=street); vehicle('CarE', PAINTS[4], tail2, (-60, 3300, GZ), parent=street, W=.97, HH=.95)
vehicle('CarF', PAINTS[5], tail2, (800, 2900, GZ), math.pi, street); vehicle('CarG', PAINTS[1], tail2, (1100, 4300, GZ), math.pi, street, .95, .94); vehicle('CarH', PAINTS[0], tail2, (800, 6200, GZ), math.pi, street); vehicle('CarI', PAINTS[2], tail2, (-420, 4700, GZ), parent=street)
def rickshaw(loc):
    e = link(bpy.data.objects.new('AutoRickshaw', None), street); e.location = loc; gr = carpaint('RickGreen', (.01, .20, .07), 0); ye = mat('RickYellow', (.80, .50, .02), .55); g = Geo()
    B_ = [(118, 200, 24, 24, 110), (128, 214, 26, 34, 110), (130, 216, 26, 80, 110), (124, 206, 24, 92, 108)]; C_ = [(122, 170, 20, 92, 92), (120, 166, 24, 150, 92), (114, 158, 30, 168, 92), (90, 130, 30, 178, 92)]; k = 28
    for R_, m_ in ((B_, gr), (C_, ye)):
        V = [(x, y, z) for w_, l_, r_, z, yc in R_ for x, y in rxy(w_, l_, r_, yc)]
        g.raw(m_, V, [(j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i) for j in range(3) for i in range(k)]+[tuple(range(3*k, 4*k))])
    o = g.make('RickBody', e, smooth=True); md = o.modifiers.new('w', 'EDGE_SPLIT'); md.split_angle = math.radians(40)
    box('RickWin', (62, 3, 30), (0, 8.5, 132), glass, 5, e); box('RickPlate', (36, 1.6, 11), (0, .2, 62), yel, .5, e); box('RickBump', (124, 7, 9), (0, 0, 32), clad, 3, e)
    for s in (-1, 1): box('RickTail', (11, 5, 15), (s*50, .5, 76), tail2, 2, e); lathe('RickTyre', [(4, -9), (19, -9), (21, -7), (21, -1), (19, 1), (4, 1)], tyre, e, (s*60, 48, 21)).rotation_euler = (0, s*math.pi/2, 0)
rickshaw((-430, 1000, GZ))
print('STREET', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
