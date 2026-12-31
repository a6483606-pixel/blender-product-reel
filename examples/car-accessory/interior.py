# SUV cabin, proportions measured from press/review photos. exec'd inside scene.py
import bmesh
CC = -55.7                      # car centreline
WX = -18.0                      # wheel / cluster centre
SX, SZ = -35.6, 2.9             # start button
tan2 = mat('TanSoftTouch', (.46, .175, .075), .47, bump=('leather', 9, .28, .03), vary=.07)
trimc = mat('CreamTrim', (.70, .62, .51), .55, bump=('leather', 9, .3, .03), vary=.06)
seatm = mat('SeatLeather', (.72, .65, .55), .42, bump=('leather', 5, .3, .04), vary=.08)
headm = mat('Headliner', (.74, .69, .61), .95, bump=('noise', 25, .3, .02))
slate = mat('DashSlate', (.045, .055, .065), .62, bump=('leather', 8, .35, .035))
satin = mat('SatinBlack', (.02, .02, .023), .42, bump=('noise', 60, .05, .005))
wood = mat('BronzeTrim', (.085, .038, .022), .25, metal=.45, coat=.6)
silver = mat('SatinSilver', (.62, .62, .63), .24, metal=1)
amb = mat('AmbientBlue', (.04, .38, 1), .4, emit=3); lampbase(amb)
carpet = mat('Carpet', (.018, .019, .021), .95, bump=('noise', 14, .8, .12))
matl = mat('MatLeather', (.034, .034, .037), .45)
creamstitch = mat('CreamThread', (.50, .42, .33), .8)
icon_w = mat('IconWhite', (.85, .88, .92), .5, emit=.5)
# perforated leather
def perforate(m, sx_, sy_):
    N, L = m.node_tree.nodes, m.node_tree.links; b_ = bsdf(m)
    tc_ = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeVectorMath'); mp.operation = 'MULTIPLY'; mp.inputs[1].default_value = (sx_, sy_, 0); L.new(tc_.outputs['Object'], mp.inputs[0])
    fr_ = N.new('ShaderNodeVectorMath'); fr_.operation = 'FRACTION'; L.new(mp.outputs[0], fr_.inputs[0])
    sb_ = N.new('ShaderNodeVectorMath'); sb_.operation = 'SUBTRACT'; sb_.inputs[1].default_value = (.5, .5, 0); L.new(fr_.outputs[0], sb_.inputs[0])
    ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(sb_.outputs[0], ln.inputs[0])
    lt = N.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = .2; L.new(ln.outputs['Value'], lt.inputs[0])
    mx_ = N.new('ShaderNodeMix'); mx_.data_type = 'RGBA'; c0 = b_.inputs['Base Color'].default_value[:]
    mx_.inputs[6].default_value = c0; mx_.inputs[7].default_value = (c0[0]*.18, c0[1]*.17, c0[2]*.16, 1); L.new(lt.outputs[0], mx_.inputs[0]); L.new(mx_.outputs[2], b_.inputs['Base Color'])
perf = mat('SeatPerforated', (.72, .65, .55), .45); perforate(perf, 1.5, 1.5)
grille = mat('SpeakerGrille', (.05, .055, .06), .45, metal=.4); perforate(grille, 1.7, 1.7)

def sm(a, b, x): t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def catmull(P, sub):
    out = []
    for i in range(len(P)-1):
        p0, p1, p2, p3 = Vector(P[max(i-1, 0)]), Vector(P[i]), Vector(P[i+1]), Vector(P[min(i+2, len(P)-1)])
        for s in range(sub):
            t = s/sub; out.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    return out+[Vector(P[-1])]
def sweep(name, prof, xs, m, sub=6, holes=(), smth=60, parent=None):
    """surface from a profile (y,z) that changes with x; holes = (cx, cz, w, h, r) get cut out"""
    rows = [catmull(prof(x), sub) for x in xs]; k = len(rows[0]); v = [(x, p.x, p.y) for x, r_ in zip(xs, rows) for p in r_]; f = []
    def inside(x, z):
        for cx, cz, w_, h_, rr_ in holes:
            dx, dz = abs(x-cx)-(w_/2-rr_), abs(z-cz)-(h_/2-rr_)
            if math.hypot(max(dx, 0), max(dz, 0)) < rr_ and dx < rr_ and dz < rr_: return True
        return False
    for i in range(len(xs)-1):
        for j in range(k-1):
            a, b_, c_, d_ = i*k+j, i*k+j+1, (i+1)*k+j+1, (i+1)*k+j
            if holes and v[a][1] < 0 and inside((v[a][0]+v[c_][0])/2, (v[a][2]+v[c_][2])/2): continue
            f.append((a, b_, c_, d_))
    return mesh(name, v, f, m, smth, parent)
def rng(a, b, step): n_ = max(2, int(round((b-a)/step))+1); return [a+(b-a)*i/(n_-1) for i in range(n_)]
def stitch(name, pts, m, r=.05, dash_=.34, gap=.16, parent=None, normal=(0, -1, 0)):
    """real little thread capsules following a path"""
    P = [Vector(p) for p in pts]; bm_ = bmesh.new(); d = 0; nxt = 0; up = Vector(normal)
    for a, b_ in zip(P, P[1:]):
        L_ = (b_-a).length
        if L_ < 1e-6: continue
        dr = (b_-a)/L_
        while nxt < d+L_:
            c_ = a+dr*(nxt-d)
            M = Matrix.Translation(c_) @ dr.to_track_quat('X', 'Z').to_matrix().to_4x4() @ Matrix.Diagonal((dash_/2, r, r, 1))
            bmesh.ops.create_uvsphere(bm_, u_segments=6, v_segments=4, radius=1, matrix=M); nxt += dash_+gap
        d += L_
    me_ = bpy.data.meshes.new(name); bm_.to_mesh(me_); bm_.free(); me_.materials.append(m); me_.shade_smooth()
    return link(bpy.data.objects.new(name, me_), parent)
def outline(name, layers, m, cap=True, parent=None, smth=40, loc=(0, 0, 0)):
    """layers = [(pts(x,z), y)] same count"""
    n_ = len(layers[0][0]); v = [(x, y, z) for P, y in layers for x, z in P]
    f = [(k*n_+i, k*n_+(i+1) % n_, (k+1)*n_+(i+1) % n_, (k+1)*n_+i) for k in range(len(layers)-1) for i in range(n_)]
    if cap: f.append(tuple(range((len(layers)-1)*n_, len(layers)*n_)))
    o = mesh(name, v, f, m, smth, parent); o.location = loc; return o
def grow_(P, d):   # offset a closed outline
    out = []; n_ = len(P)
    for i in range(n_):
        a, b_ = Vector(P[i-1]), Vector(P[(i+1) % n_]); t = (b_-a)
        t = t/(t.length or 1); out.append((P[i][0]+t.y*d, P[i][1]-t.x*d))
    return out

# ===== tan dash band =====
XL, XR = -127.0, 15.5
def zbot(x): return 4.8-8.4*sm(-112, -74, x)*(1-sm(-34, -14, x))
def ztop(x): return 10.4+7.4*max(sm(-108.0, -110.5, -(-x)) if False else (1-sm(-111.5, -108.5, x)), sm(-3.2, -.6, x))
def endcap(x):
    t = max((x-(XR-5))/5, ((XL+5)-x)/5, 0); return 1-math.sqrt(max(0, 1-t*t))
def tanprof(x):
    zb, zt, e = zbot(x), ztop(x), endcap(x); y0 = 9*e; mid = (zt+zb)/2; s = 1-.35*e
    q = lambda y, z: (y+y0, mid+(z-mid)*s)
    lip = zb+1.2
    return [q(5, zt+.1), q(0, zt+.15), q(-3.4, zt-.1), q(-5.0, zt-1.3), q(-5.7, zt*.62+lip*.38), q(-5.8, zt*.35+lip*.65), q(-5.4, lip+.35), q(-4.5, zb+.35), q(-3.0, zb), q(5, zb+.1)]
VENTR = (6.1, 12.9, 11.6, 5.8, 1.5); VENTL = (-117.0, 12.9, 10.4, 5.2, 1.4); VENTC = (CC, 1.6, 28.6, 4.3, 1.2)
xs = rng(XL, XR, .15); band = sweep('TanBand', tanprof, xs, tan2, 28, (VENTR, VENTL, VENTC))
def tan_y(x, z):
    best = min((abs(p.y-z), p.x) for p in catmull(tanprof(x), 24) if p.x < 0 or endcap(x) > .3); return best[1]
seamz = lambda x: 6.3+(1.2*sm(-3, 6, x))
SP = [(x, tan_y(x, seamz(x))-.02, seamz(x)) for x in rng(XL+2.5, XR-2.2, .8)]
tube('BandSeam', [(x, y+.05, z) for x, y, z in SP], .07, thread); stitch('BandStitch', [(x, y-.03, z-.42) for x, y, z in SP], thread, .055)
def vent(tag, V, y, nv, hub=True):
    cx_, cz_, w_, h_, r_ = V
    loft(tag+'Ring', [(w_-.5, h_-.5, r_-.2, y+3), (w_-.5, h_-.5, r_-.2, y-.05), (w_-.1, h_-.1, r_, y-.42), (w_+.45, h_+.45, r_+.2, y-.5), (w_+.9, h_+.9, r_+.4, y-.15), (w_+.9, h_+.9, r_+.4, y+1.2)], silver, False, False, (cx_, 0, cz_), 50)
    loft(tag+'Inner', [(w_-.5, h_-.5, r_-.2, y+.3), (w_-.9, h_-.9, r_-.3, y+7)], satin, False, True, (cx_, 0, cz_))
    for i in range(nv): box(tag+'Vane', (.14, 2.4, h_-.8), (cx_-w_/2+.7+(w_-1.4)*(i+1)/(nv+1), y+3.4, cz_), satin, .05, rot=(0, 0, .3))
    for i in (-1, 0, 1): box(tag+'Slat', (w_-1.0, 1.9, .16), (cx_, y+1.0, cz_+i*h_*.24), satin, .06, rot=(math.radians(-9), 0, 0))
vent('VentR', VENTR, -5.4, 9); vent('VentL', VENTL, -5.4, 8); vent('VentC', VENTC, -5.45, 26)
box('TabR', (w := 4.6, .5, .28), (6.1, -5.1, 12.9), silver, .12); box('TabRk', (1.3, .8, .7), (6.1, -5.3, 12.9), silver, .2); box('TabL', (4, .5, .28), (-117, -5.1, 12.9), silver, .12)
box('CSplit', (2.2, 2.6, 3.7), (CC, -3.0, 1.6), satin, .3)
for s in (-1, 1): box('TabC', (2.6, .7, .6), (CC+s*7.4, -5.25, 1.6), silver, .2)
# ===== start button, same position as the real car: right of the centre vents =====
SY = tan_y(SX, SZ)
loft('StartRing', [(4.7, 4.7, 2.35, SY+1), (4.7, 4.7, 2.35, SY-.25), (4.5, 4.5, 2.25, SY-.42), (4.1, 4.1, 2.05, SY-.38), (4.0, 4.0, 2.0, SY+.2)], silver, False, False, (SX, 0, SZ), 60)
loft('StartWell', [(4.06, 4.06, 2.03, SY-.1), (4.0, 4.0, 2.0, SY-.12)], dark, False, True, (SX, 0, SZ))
start = loft('StartButton', [(3.8, 3.8, 1.9, SY+.2), (3.8, 3.8, 1.9, SY-.25), (3.6, 3.6, 1.8, SY-.4), (3.2, 3.2, 1.6, SY-.43)], piano, False, True, (SX, 0, SZ))
grey = mat('StartInk', (.7, .72, .75), .5, emit=.35)
text('START', 'START', .56, (0, SY-.45, -.08), grey, start, 'bahnschrift.ttf'); text('STOP', 'STOP', .56, (0, SY-.45, -.76), grey, start, 'bahnschrift.ttf'); text('ENG', 'ENGINE', .3, (0, SY-.45, .38), grey, start, 'bahnschrift.ttf')
sled = mat('StartLED', (1, .05, .02), .4, emit=1.0); lampbase(sled)
loft('StartLED', [(.9, .22, .1, SY-.4), (.9, .22, .1, SY-.46)], sled, False, True, (0, 0, .95), parent=start)

# ===== triple screen =====
scr = link(bpy.data.objects.new('TripleScreen', None)); scr.location = (CC, -.6, 17.6); scr.rotation_euler = (math.radians(-8), 0, 0)
loft('ScreenBody', [(107.8, 15.0, .8, 1.6), (107.8, 15.0, .8, .1), (107.4, 14.6, .7, -.02)], piano, True, True, parent=scr)
loft('ScreenFrame', [(108.2, 15.4, .95, 1.0), (108.2, 15.4, .95, 0), (107.9, 15.1, .85, -.1), (107.5, 14.7, .75, -.03)], gun, False, False, parent=scr)
uim = bpy.data.materials.new('ScreenUI'); uim.use_nodes = True; N, L = uim.node_tree.nodes, uim.node_tree.links; ub = bsdf(uim)
it = N.new('ShaderNodeTexImage'); it.image = bpy.data.images.load(os.path.join(HERE, 'ui', 'screens.png')); it.image.pack()
L.new(it.outputs[0], ub.inputs['Emission Color']); ub.inputs['Emission Strength'].default_value = 1.15; ub.inputs['Base Color'].default_value = (.003, .003, .004, 1); ub.inputs['Roughness'].default_value = .16; ub.inputs['Specular IOR Level'].default_value = .22
me_ = bpy.data.meshes.new('ScreenUI'); me_.from_pydata([(-53.5, 0, -7.2), (53.5, 0, -7.2), (53.5, 0, 7.2), (-53.5, 0, 7.2)], [], [(0, 1, 2, 3)]); uv = me_.uv_layers.new()
for i, c_ in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c_
me_.materials.append(uim); so = link(bpy.data.objects.new('ScreenUI', me_), scr); so.location = (0, -.05, 0)
GX1, GX2, CXL, GZ, FT = 28.2, 47.2, 37.7, -.2, 'bahnschrift.ttf'
needle = link(bpy.data.objects.new('Needle', None), scr); needle.location = (GX2, -.12, GZ); tube('NeedleT', [(2.4, 0, 0), (4.35, 0, 0)], .075, uired, parent=needle)
text('Gear', 'D', 2.6, (GX2, -.12, .15), white, scr, FT); text('GearL', 'Gear', .55, (GX2, -.12, -1.55), white, scr, FT); text('kmh', 'km/h', .55, (GX1, -.12, -1.55), white, scr, FT)
spd = [(1, 0)]+[(S7+18+5*i, [2, 5, 8, 11, 14, 17, 19, 21, 23][i]) for i in range(9)]
for i, (fr, val) in enumerate(spd):
    o = text('Speed', str(val), 2.5, (GX1, -.12, .15), white, scr, FT)
    for a, h in ((0, True), (fr, False), (spd[i+1][0] if i+1 < len(spd) else END+1, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=a)
t1 = text('StopMsg', 'ENGINE\nAUTO STOP', 1.35, (CXL, -.12, .5), uiamber, scr, FT); t2 = text('RunMsg', 'ENGINE ON', 1.35, (CXL, -.12, .1), uigreen, scr, FT)

# ===== dash top =====
dt = sweep('DashTopPad', lambda x: [(-.4, 23.6), (.4, 25.3), (3, 26.1), (14, 26.6), (34, 27.4), (52, 26.4), (66, 23)], rng(-128, 17, 3), slate, 6)
sweep('DashShoulderR', lambda x: [(1.5, 17.6), (-1.6, 18.3), (-2.0, 20), (-.8, 23.5), (4, 26.2)], rng(-2.4, 16.5, .6), slate, 6); sweep('DashShoulderL', lambda x: [(1.5, 17.6), (-1.6, 18.3), (-2.0, 20), (-.8, 23.5), (4, 26.2)], rng(-128, -109.2, .6), slate, 6)
for i in range(6): box('DefrostR', (6.5, .5, .25), (8, 5+i*1.0, 26.35+i*.03), satin, .08)
loft('CenterSpeakerTrim', [(37, 20, 5, 0), (37, 20, 5, -1.5), (35.6, 18.6, 4.6, -2.0)], silver, False, False, (CC, 15.5, 26.2)).rotation_euler = (math.radians(-90), 0, 0)
loft('CenterSpeaker', [(35.8, 18.8, 4.6, -.6), (35.4, 18.4, 4.5, -1.7)], grille, False, True, (CC, 15.5, 26.2)).rotation_euler = (math.radians(-90), 0, 0)
bon = mat('Bonnet', (.012, .013, .016), .12, metal=.3, coat=1)
sweep('Bonnet', lambda x: [(68, 10), (72, 19-((x-CC)/80)**4*7), (100, 21-((x-CC)/80)**4*8+1.6*math.exp(-((abs(x-CC)-38)/9)**2)), (150, 18-((x-CC)/80)**4*9+1.2*math.exp(-((abs(x-CC)-36)/9)**2)), (185, 9-((x-CC)/80)**4*9), (195, -8)], rng(CC-88, CC+88, 3), bon, 6)
sweep('ScreenBase', lambda x: [(60, 22), (63, 25.2), (69, 23), (74, 17)], rng(CC-84, CC+84, 6), satin, 4)


# ===== cream lower dash =====
knee = lambda x: [(6, zbot(x)+.3), (.6, zbot(x)-.5), (1.2, 2.2 if zbot(x) > 3 else zbot(x)-1.6), (2.7, 0 if zbot(x) > 3 else zbot(x)-3), (3.2, -5), (5.5, -10.5), (11, -14.5), (20, -16)]
sweep('KneePanel', knee, rng(-40.5, 15, .8), trimc, 7)
glove = lambda x: [(6, zbot(x)+.3), (-1.4, zbot(x)-.35), (-3.6, zbot(x)*.6-2.3), (-3.9, -6), (-2.0, -11), (4, -14.5), (16, -15.5)]
sweep('GloveBox', glove, rng(-126, -71, .8), trimc, 7)
tube('AmbientL', [(x, tan_y(x, zbot(x)+.3)+1.8, zbot(x)-.12) for x in rng(-124, -72, 1)], .2, amb); tube('AmbientR', [(x, -1.6, zbot(x)-.1) for x in rng(-31, 14, 1)], .1, amb)
gx = [(-120, -.6), (-74, -4.6)]
tube('GloveGap', [(x, -3.95, 1.0-3.4*sm(-112, -74, x)) for x in rng(-121, -75, 1)], .06, dark); tube('GloveGapS', [(-75, -3.95+.3*abs(t-3)/6, -2.4-t) for t in range(0, 9)], .06, dark)
box('GlovePull', (6, .5, 1.1), (-80, -3.9, -4.2), satin, .35)
for i in range(3): box('KneeVent', (2.6, .12, .16), (-31, .95, .3-i*.6), dark, .05)
box('SideDark', (4, 30, 50), (18.5, 15, -8), satin, 1)

# ===== centre stack =====
def tilted(name, rows, m, lat=8, smth=60):   # rows: (halfwidth, y, z)
    P = catmull([(a, b_, c_) for a, b_, c_ in rows], 6); v = [(CC+p.x*(2*i/lat-1), p.y, p.z) for p in P for i in range(lat+1)]; k = lat+1
    return mesh(name, v, [(j*k+i, j*k+i+1, (j+1)*k+i+1, (j+1)*k+i) for j in range(len(P)-1) for i in range(lat)], m, smth)
HV = link(bpy.data.objects.new('HVAC', None)); HV.location = (CC, -4.0, -6.0); HV.rotation_euler = (math.radians(-28), 0, 0)
loft('HVACpanel', [(24.4, 3.6, .3, 1), (24.4, 3.6, .3, 0), (24.1, 3.3, .25, -.12)], piano, False, True, parent=HV)
loft('HVAClip', [(24.8, .28, .1, .5), (24.8, .28, .1, -.35)], silver, False, True, parent=HV, loc=(0, 0, -1.95))
for i, g in enumerate(('A/C', 'AUTO', '21\u00b0', '', 'MAX', '21\u00b0', 'OFF')):
    if g: text('hv', g, .78, (-9.6+3.2*i, -.15, 0), icon_w, HV, FT)
haz = mat('HazardRed', (1, .04, .03), .4, emit=1.6); tube('Hazard', [(-.55, -.15, -.45), (.55, -.15, -.45), (0, -.15, .5)], .07, haz, True, HV)
tilted('StackGloss', [(12.2, -3.4, -8.2), (11.9, -5.2, -14), (11.5, -9.0, -21), (11.2, -15, -25.4)], piano)
tilted('TrayLine', [(9.5, -9.35, -20.2), (9.5, -9.75, -20.9)], silver, 1)
for s in (-1, 1):       # cream legs either side of the stack
    rows = catmull([(12.3, -3.2, -3.4), (12.6, -5.6, -9), (13.0, -9.6, -17), (13.4, -17, -23.5), (13.0, -28, -26.2), (12.4, -50, -26.8), (12.2, -92, -26.8)], 7); v = []; k = 7
    for p in rows:
        for a, d_ in ((0, 3), (0, .3), (.5, -.4), (1.6, -.6), (2.7, -.3), (3.3, .5), (3.6, 4)): v.append((CC+s*(p.x+a), p.y+d_*.8, p.z+(-d_*.6)))
    mesh('StackLeg', v, [(j*k+i, j*k+i+1, (j+1)*k+i+1, (j+1)*k+i) for j in range(len(rows)-1) for i in range(k-1)], trimc, 60)
# ===== console =====
box('ConsoleBase', (27.5, 78, 22), (CC, -52, -38), trimc, 2.2, seg=5)
loft('ConsoleTop', [(23.4, 46, 2.6, 0), (23.4, 46, 2.6, -1.4), (22.8, 45.4, 2.4, -1.75)], piano, False, True, (CC, -38, -27)).rotation_euler = (math.radians(-90), 0, 0)
loft('ConsoleTrim', [(23.9, 46.5, 2.8, 0), (23.9, 46.5, 2.8, -1.5), (23.5, 46.1, 2.7, -1.7), (23.2, 45.8, 2.6, -1.55)], silver, False, False, (CC, -38, -27)).rotation_euler = (math.radians(-90), 0, 0)
CT = -25.2
def flat(o): o.rotation_euler = (math.radians(-90), 0, 0); return o
flat(loft('ShiftPlate', [(9.6, 14, 1.6, 0), (9.6, 14, 1.6, -.25), (9.2, 13.6, 1.5, -.35)], satin, False, True, (CC-4.6, -29, CT))); flat(loft('ShiftRing', [(10, 14.4, 1.8, .1), (10, 14.4, 1.8, -.3), (9.6, 14, 1.6, -.36)], silver, False, False, (CC-4.6, -29, CT)))
gt = link(bpy.data.objects.new('Shifter', None)); gt.location = (CC-4.6, -29, CT); gt.rotation_euler = (math.radians(12), 0, 0)
def lathe(name, rz, m, parent=None, loc=(0, 0, 0), sx_=1, sy_=1, n_=32):
    v = [(r_*sx_*math.cos(i/n_*math.tau), r_*sy_*math.sin(i/n_*math.tau), z) for r_, z in rz for i in range(n_)]
    f = [(k*n_+i, k*n_+(i+1) % n_, (k+1)*n_+(i+1) % n_, (k+1)*n_+i) for k in range(len(rz)-1) for i in range(n_)]+[tuple(range((len(rz)-1)*n_, len(rz)*n_))]
    o = mesh(name, v, f, m, 45, parent); o.location = loc; return o
lathe('Boot', [(4.0, .3), (3.7, 1.2), (3.0, 2.2), (2.5, 3.6), (1.7, 5), (1.45, 7)], blkl, gt); lathe('ShiftCollar', [(1.6, 6.8), (1.65, 7.6), (1.5, 7.9)], silver, gt)
lathe('ShiftKnob', [(1.5, 7.8), (1.7, 9), (2.1, 11.5), (2.35, 13.6), (2.3, 15), (1.9, 15.9), (1.0, 16.3)], blkl, gt, sy_=1.25); box('KnobInlay', (.5, 3, 4.6), (2.2, 0, 13), silver, .2, gt)
for i, g in enumerate('PRND'): text('prnd', g, 1.0, (CC+.9, -24.5-i*2.1, CT+.05-(-.1)), icon_w, None, FT, rot=(0, 0, 0))
for i in range(2):
    for j in range(3): flat(loft('ConsBtn', [(2.6, 1.9, .3, 0), (2.6, 1.9, .3, -.25), (2.4, 1.7, .25, -.32)], satin, False, True, (CC+4.6+i*3.1, -25-j*2.5, CT)))
lathe('DriveKnob', [(2.7, 0), (2.7, .5), (2.4, .6), (2.4, 1.9), (2.2, 2.1)], silver, None, (CC+6, -36.5, CT)); lathe('DriveKnobTop', [(2.1, 2.0), (2.0, 2.16)], piano, None, (CC+6, -36.5, CT))
for x_, y_ in ((CC-5.4, -44), (CC-5.4, -53.5)):
    lathe('CupRing', [(3.9, 0), (4.35, .1), (4.35, .3), (3.9, .4), (3.7, .2), (3.6, -.2)], silver, None, (x_, y_, CT)); lathe('Cup', [(3.7, .22), (3.4, .24)], dark, None, (x_, y_, CT))
flat(loft('PhoneTray', [(9.6, 17, 1.4, 0), (9.6, 17, 1.4, -.12)], carpet, False, True, (CC+5.6, -49, CT)))
arm = loft('Armrest', [(22, 34, 4, 0), (23.4, 35.4, 4.6, -1.2), (23.8, 35.8, 4.8, -3.4), (23, 35, 4.6, -5.0), (20.5, 32.5, 4, -5.8), (14, 26, 3, -6.1)], seatm, False, True, (CC, -79, -21), 70); flat(arm)
stitch('ArmStitch', [(CC-9.6, y, -15.25) for y in rng(-94, -64, 1)], creamstitch, .06, normal=(0, 0, 1)); stitch('ArmStitch2', [(CC+9.6, y, -15.25) for y in rng(-94, -64, 1)], creamstitch, .06, normal=(0, 0, 1))

# ===== seats =====
def seat(cx_, tag):
    W, D, Y0 = 53, 54, -43
    def h(u, v_):   # u -1..1 across, v 0 front..1 back
        bol = 4.6*sm(.58, .84, abs(u))*(.45+.55*v_); edge = -7.5*max(0, (abs(u)-.88)/.12)**2.2; fr_ = -9*(1-sm(0, .16, v_))**2.2
        return -10.5+bol+edge+fr_-2.2*v_+.55*math.cos(u*math.pi/1.2)*(abs(u) < .6)-.55*math.exp(-((abs(u)-.58)/.022)**2)-(.5*math.exp(-((v_-.34)/.012)**2) if abs(u) < .58 else 0)
    nu, nv = 110, 80; v = [(cx_+W/2*(2*i/nu-1)*(1-.05*(1-j/nv)), Y0-D*j/nv-(0 if j else 0), h(2*i/nu-1, j/nv)) for j in range(nv+1) for i in range(nu+1)]; k = nu+1
    fs = [(j*k+i, j*k+i+1, (j+1)*k+i+1, (j+1)*k+i) for j in range(nv) for i in range(nu)]
    o = mesh(tag, v, fs, seatm, 70); o.data.materials.append(perf)
    for p in o.data.polygons:
        i, j = p.index % nu, p.index//nu
        if abs(2*(i+.5)/nu-1) < .57 and j/nv > .1: p.material_index = 1
    for s in (-1, 1): stitch(tag+'St', [(cx_+s*W/2*.625, Y0-D*q, h(.625, q)+.05) for q in rng(.05, 1, .02)], creamstitch, .07, normal=(0, 0, 1))
    tube(tag+'Pipe', [(cx_+W/2*u*.95, Y0+.25, h(u, 0)+.6) for u in rng(-.93, .93, .03)], .28, tan2)
    v2 = [(cx_+W/2*.95*(2*i/30-1), Y0-q, z) for q, z in ((-.2, -26.5), (.1, -20), (1.5, -30)) for i in range(31)]
    mesh(tag+'Skirt', v2, [(j*31+i, j*31+i+1, (j+1)*31+i+1, (j+1)*31+i) for j in range(2) for i in range(30)], seatm); box(tag+'Base', (46, 46, 14), (cx_, Y0-26, -35), satin, 2)
seat(WX, 'DriverSeat'); seat(2*CC-WX, 'PassengerSeat')

# ===== steering wheel =====
wheel = link(bpy.data.objects.new('Wheel', None)); wheel.location = (WX, -28, 13.0); wheel.rotation_euler = (math.radians(-24), 0, 0)
R_ = 17.4
def rimpt(a): c_, s_ = math.cos(a), math.sin(a); return Vector((R_*1.03*c_, 0, R_*(.965*s_ if s_ > 0 else -.94*abs(s_)**.93)))
def rim(name, a0, a1, m, off=0, n_=60):
    v = []; k = 20
    for i in range(n_+1):
        a = math.radians(a0+(a1-a0)*i/n_); p = rimpt(a); T_ = (rimpt(a+.01)-rimpt(a-.01)).normalized(); O_ = Vector((T_.z, 0, -T_.x))
        g = 1+.09*(math.exp(-((math.degrees(a) % 360-28)/9)**2)+math.exp(-((math.degrees(a) % 360-152)/9)**2))   # thumb rests
        for j in range(k):
            b_ = j/k*math.tau; v.append(tuple(p+O_*(1.42*g+off)*math.cos(b_)+Vector((0, 1, 0))*(1.68+off)*math.sin(b_)))
    f = [(i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j) for i in range(n_) for j in range(k)]+[tuple(range(k)), tuple(range(n_*k, n_*k+k))]
    return mesh(name, v, f, m, 60, wheel)
for nm, a0, a1, m in (('RimTop', 42.6, 137.4, blkl), ('RimLeft', 138, 222, tan2), ('RimBottom', 222.6, 317.4, blkl), ('RimRight', 318, 402, tan2)): rim(nm, a0, a1, m)
for a in (42.3, 137.7, 222.3, 317.7): rim('RimSeam', a-.25, a+.25, dark, -.03, 2)
for a0, a1, m in ((44, 136, creamstitch), (139, 221, blkl), (224, 316, creamstitch), (319, 401, blkl)):
    for sd in (-1, 1): stitch('RimStitch', [tuple(rimpt(math.radians(a))*(1-1.40/R_)+Vector((0, -.35+sd*.16, 0))) for a in rng(a0, a1, 1.2)], m, .045, .30, .2, wheel)
def lens(hw, up, dn, pw=2.5, n_=60):
    def side(k_, h_):
        out = []
        for i in range(n_):
            u = math.cos(math.pi*i/n_); a = abs(u); body = 1-.42*a**1.9; e = max(0, (a-.86)/.14); out.append((hw*u, h_*body*math.sqrt(max(0, 1-e**2.4))))
        return out
    return side(1, up)+[(-x, -z) for x, z in side(1, dn)]
A = lens(16.3, 4.6, 5.2, 2.6); outline('HubShell', [(lens(14, 5.4, 6.4), 4), (lens(16.6, 5.3, 6.3, 2.6), .6), (lens(16.7, 5.0, 5.9, 2.6), -.9), (lens(16.2, 4.55, 5.2, 2.6), -1.35)], satin, True, wheel, 50)
B_ = lambda d: lens(15.4-d, 4.15-d*.6, 4.55-d*.6, 2.8)
outline('HubGloss', [(B_(0), -1.1), (B_(.05), -1.6), (B_(.35), -1.95), (B_(.8), -2.12), (B_(1.6), -2.2)], piano, True, wheel, 60)
outline('HubChin', [([(x*.62, z*.55-5.2) for x, z in lens(13, 4, 7)], 3), ([(x*.62, z*.55-5.2) for x, z in lens(13, 4, 7)], .4), ([(x*.58, z*.5-5.2) for x, z in lens(13, 4, 7)], -.5)], satin, True, wheel, 50)
for s in (-1, 1):       # switch pods
    c0 = s*10.2; F_ = -2.24
    pod = [(c0-s*2.8, 2.55), (c0+s*1.6, 2.05), (c0+s*2.9, 1.2), (c0+s*3.0, -1.2), (c0+s*1.6, -2.3), (c0-s*2.8, -2.9)]
    tube('PodLine', [(x, F_-.02+.05*abs(x-c0)*0, z) for x, z in pod], .045, gun, True, wheel); tube('PodMid', [(c0, F_, 2.25), (c0, F_, -2.6)], .035, gun, parent=wheel)
    for q in (-1, 1): box('Toggle', (2.25, .7, .75), (c0+q*1.28-s*.1, F_-.25, -.15), silver, .22, wheel); box('ToggleSlot', (2.5, .2, 1.1), (c0+q*1.28-s*.1, F_-.0, -.15), dark, .1, wheel)
    for (x, z, g) in ((c0-1.3, 1.45, 'MODE' if s < 0 else 'SET'), (c0+1.3, 1.3, 'MENU'), (c0-1.3, -1.75, 'OK'), (c0+1.3, -1.7, 'VOL')): text('swi', g, .5, (x, F_-.06, z), icon_w, wheel, FT)
text('AIRBAG', 'AIRBAG', .42, (0, -2.44, -3.05), icon_w, wheel, FT)
# column + stalks
loft('Column', [(17, 12, 4, 10), (16.5, 11.5, 4.2, -4), (14.5, 10.5, 4.4, -14), (11, 9, 4, -20)], satin, True, True, (WX, 0, 6.5), 60)
loft('ColumnGap', [(16.8, .14, .05, -3)]*1+[(14.7, .14, .05, -13.6)], dark, False, True, (WX, 0, 6.2))
for s in (-1, 1):
    tube('Stalk', [(WX+s*6, -15, 10.5), (WX+s*13, -17, 12), (WX+s*17.5, -17.6, 12.7)], .72, satin); box('StalkEnd', (4.6, 1.9, 2.2), (WX+s*18.4, -17.7, 12.9), satin, .6, rot=(0, -s*.16, 0)); box('StalkCap', (.7, 1.9, 2.1), (WX+s*21, -17.7, 13.3), silver, .3, rot=(0, -s*.16, 0))
    text('stk', 'AUTO' if s > 0 else 'OFF', .55, (WX+s*18.4, -18.7, 13.2), icon_w, None, FT)

# ===== doors, pillars, roof =====
for s, xd in ((1, 22.0), (-1, 2*CC-22.0)):
    f_ = lambda q: xd+s*q
    def slab(nm, zy, d_, m, bev=.8):   # (y0,y1,z0,z1)
        y0, y1, z0, z1 = zy; return box(nm, (3.2, y1-y0, z1-z0), (f_(d_), (y0+y1)/2, (z0+z1)/2), m, bev, seg=4)
    slab('DoorTop', (-120, 2, 14, 24), 1.0, slate, 1.4); slab('DoorTan', (-120, 1, 3.5, 15), .2, tan2, 1.5); slab('DoorCream', (-120, 1, -34, 4.2), 1.2, trimc, 1.8)
    stitch('DoorStitch', [(f_(-1.45), y, 5.2) for y in rng(-110, -2, 1)], thread, .055)
    g = loft('DoorSpeaker', [(9, 7.5, 2.4, .3), (8.8, 7.3, 2.3, -.25)], grille, False, True, (f_(-1.45), -8, 9.6)); g.rotation_euler = (0, 0, -s*math.pi/2)
    tube('DoorGrab', [(f_(-1.5+(-2.6)*math.sin(t*math.pi)), -14-t*52, 2.5-15*t+6*math.sin(t*math.pi)) for t in rng(0, 1, .04)], 1.35, wood)
    box('DoorPull', (.8, 11, 1.7), (f_(-2.0), -34, 9.5), silver, .5); box('DoorPullWell', (.4, 14, 4.6), (f_(-1.4), -34, 9.5), dark, .15); box('DoorSw', (4.5, 18, 1.2), (f_(-2.4), -48, -8.5), piano, .4)
    for i in range(4): box('WinSw', (1.2, 2.2, .7), (f_(-2.9), -43-i*3, -7.7), satin, .25)
    # A pillar as a flattened swept tube
    P = catmull([(f_(1), 58, 24), (f_(-1), 30, 42), (f_(-5), 4, 60), (f_(-10), -26, 74), (f_(-13), -60, 79)], 8); v = []; k = 16
    for i, p in enumerate(P):
        T_ = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized(); X_ = Vector((1, 0, 0)); U_ = T_.cross(X_).normalized(); V_ = U_.cross(T_)
        for j in range(k): b_ = j/k*math.tau; v.append(tuple(p+V_*6.4*math.copysign(abs(math.cos(b_))**.7, math.cos(b_))+U_*3.0*math.copysign(abs(math.sin(b_))**.7, math.sin(b_))))
    mesh('APillar', v, [(i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j) for i in range(len(P)-1) for j in range(k)], headm, 60)
roof = []
roof.append(sweep('Headliner', lambda x: [(-6, 73.6-((x-CC)/75)**2*3), (-9, 72.6-((x-CC)/75)**2*3), (-14, 73.8-((x-CC)/75)**2*3), (-40, 79-((x-CC)/75)**2*5), (-120, 82-((x-CC)/75)**2*5)], rng(2*CC-14, 14, 4), headm, 6))
for s in (-1, 1):
    cxv = CC+s*37; vz = box('SunVisor', (46, 17, 2.0), (cxv, -21, 73.4), headm, .95, rot=(math.radians(-11), 0, 0), seg=5); roof.append(vz); roof.append(stitch('VisorSt', [(x, -13.6, 71.0) for x in rng(cxv-20, cxv+20, 1)], creamstitch, .06))
    roof.append(box('VisorClip', (3.4, 1.6, 1.8), (CC+s*13.6, -13, 72.6), headm, .5))
oc = box('OverheadConsole', (21, 22, 4), (CC, -24, 74), headm, 1.6, rot=(math.radians(-10), 0, 0), seg=5); roof.append(oc)
lampm = mat('RoofLamp', (1, .93, .8), .3, emit=1.6)
for s in (-1, 1): roof.append(lathe('RoofLamp', [(2.6, 0), (2.5, -.3), (2.0, -.4)], lampm, None, (CC+s*6, -22, 72.0), sx_=1.25))
roof.append(box('OHswitch', (5, 5, .8), (CC, -22, 72.0), satin, .3))
mir_ = link(bpy.data.objects.new('MirrorArm', None)); mir_.location = (CC, -6, 62); mir_.rotation_euler = (math.radians(6), 0, math.radians(14))
roof += [box('MirrorMount', (13, 9, 9), (CC, -3, 71), satin, 3, seg=5), tube('MirrorStem', [(CC, -4, 68), (CC, -5.5, 63)], .8, satin)]
roof.append(loft('MirrorShell', [(23, 5.6, 1.8, 2.8), (25.4, 7.2, 2.2, 1.2), (25.6, 7.4, 2.3, -.3), (25.0, 6.8, 2.0, -.5)], satin, True, True, parent=mir_)); roof.append(loft('MirrorGlass', [(24.6, 6.4, 1.8, -.5), (24.4, 6.2, 1.7, -.56)], mat('MirrorGlass', (.9, .9, .9), .01, metal=1), False, True, parent=mir_))
for o in roof:
    for a in ('visible_diffuse', 'visible_shadow'): setattr(o, a, False)   # roof is seen and reflected but doesn't black out the cabin

# ===== floor =====
box('Floor', (190, 140, 2), (CC, -30, -44), carpet); box('Firewall', (190, 4, 44), (CC, 40, -26), carpet, 1)
for cxm in (WX, 2*CC-WX):       # quilted mats
    flat(loft('Mat', [(56, 62, 5, 0), (56, 62, 5, -.9), (55, 61, 4.6, -1.2)], matl, False, True, (cxm, -14, -43)))
    for i in range(-9, 10):
        for s in (1, -1):
            c_ = i*6.2; a_, b_ = [], []
            pts = [(cxm+c_+s*t, -14+t, -41.75) for t in rng(-29, 29, 1) if abs(c_+s*t) < 26.5]
            if len(pts) > 3: stitch('MatSt', pts, line, .09, .5, .22, normal=(0, 0, 1))
for x, w_, h_ in ((WX+5, 8.5, 6), (WX+17, 5.2, 14)):
    p = box('Pedal', (w_, 1.4, h_), (x, 16, -28), satin, .6, rot=(math.radians(-28), 0, 0))
    for k in range(4): box('PedalRib', (w_*.8, .5, .5), (0, -.8, -h_*.35+k*h_*.23), silver, .15, parent=p)

# ===== image textures: colour + roughness + normal maps, seamless tri-planar projection =====
def tximg(f):
    p_ = os.path.join(HERE_TX, f); im = bpy.data.images.get(f) or bpy.data.images.load(p_); im.name = f; im.colorspace_settings.name = 'Non-Color'
    if not im.packed_file: im.pack()
    return im
HERE_TX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
AO_D = 5.0
def tx(m, layers, col=1.0, gain=1.1, rough=None, ramt=.6, coat=None, rmid=.5, ao=.8):
    # layers: [(set, tile size in cm, normal strength)]; the first one also drives colour and roughness
    N, L = m.node_tree.nodes, m.node_tree.links; b_ = bsdf(m); c0 = b_.inputs['Base Color'].default_value[:]; r0 = b_.inputs['Roughness'].default_value if rough is None else rough
    for s_ in ('Base Color', 'Normal', 'Roughness'):
        for l_ in list(b_.inputs[s_].links): L.remove(l_)
    while True:     # drop the old procedural nodes
        dead = [n for n in N if n.type != 'OUTPUT_MATERIAL' and not any(o.links for o in n.outputs)]
        if not dead: break
        for n in dead: N.remove(n)
    def vm(op, a, b=None, sc_=None):
        n = N.new('ShaderNodeVectorMath'); n.operation = op
        for i, q in ((0, a), (1, b)):
            if q is None: continue
            if isinstance(q, (tuple, list)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        if sc_ is not None:
            if isinstance(sc_, (int, float)): n.inputs['Scale'].default_value = sc_
            else: L.new(sc_, n.inputs['Scale'])
        return n.outputs[0]
    def mth(op, a, b, c=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for i, q in enumerate((a, b, c)):
            if q is None: continue
            if isinstance(q, (int, float)): n.inputs[i].default_value = q
            else: L.new(q, n.inputs[i])
        return n.outputs[0]
    def comb(x=0, y=0, z=0):
        n = N.new('ShaderNodeCombineXYZ')
        for i, q in enumerate((x, y, z)):
            if q != 0: L.new(q, n.inputs[i])
        return n.outputs[0]
    def sep(v):
        n = N.new('ShaderNodeSeparateXYZ'); L.new(v, n.inputs[0]); return n.outputs
    tc_ = N.new('ShaderNodeTexCoord'); P_, Nn = tc_.outputs['Object'], tc_.outputs['Normal']
    a_ = sep(vm('ABSOLUTE', Nn)); w_ = [mth('POWER', a_[i], 6.0) for i in range(3)]; tot = mth('ADD', mth('ADD', w_[0], w_[1]), w_[2]); w_ = [mth('DIVIDE', q, tot) for q in w_]
    nrm = Nn
    for li, (set_, tile, ns) in enumerate(layers):
        q = sep(vm('SCALE', P_, sc_=1/tile)); uv = (comb(q[1], q[2]), comb(q[0], q[2]), comb(q[0], q[1])); msum = None
        for i in range(3):
            def samp(f):
                t = N.new('ShaderNodeTexImage'); t.image = tximg(f); t.interpolation = 'Linear'; L.new(uv[i], t.inputs['Vector']); return t.outputs['Color']
            d_ = sep(vm('MULTIPLY_ADD', samp(set_+'_n.png'), (2, 2, 2))); vadd = d_[0].node.inputs[0].links[0].from_node; vadd.inputs[2].default_value = (-1.0039, -1.0039, -1)
            v = comb(0, d_[0], d_[1]) if i == 0 else comb(d_[0], 0, d_[1]) if i == 1 else comb(d_[0], d_[1], 0)
            nrm = vm('ADD', nrm, vm('SCALE', v, sc_=mth('MULTIPLY', w_[i], ns)))
            if li == 0:
                c = vm('SCALE', samp(set_+'_m.png'), sc_=w_[i]); msum = c if msum is None else vm('ADD', msum, c)
        if li == 0:
            s = sep(msum); f = mth('MULTIPLY_ADD', s[0], col*gain, 1-col)
            if ao:      # ambient occlusion: creases, gaps and contact edges go darker
                an = N.new('ShaderNodeAmbientOcclusion'); an.samples = 6; an.inputs['Distance'].default_value = AO_D; f = mth('MULTIPLY', f, mth('MULTIPLY_ADD', mth('POWER', an.outputs['AO'], 1.3), ao, 1-ao))
            L.new(vm('SCALE', c0[:3], sc_=f), b_.inputs['Base Color'])
            rr_ = mth('MULTIPLY_ADD', s[1], ramt, r0-ramt*rmid); cl = N.new('ShaderNodeClamp'); cl.inputs[1].default_value = .03; L.new(rr_, cl.inputs[0]); L.new(cl.outputs[0], b_.inputs['Roughness'])
            if coat is not None: L.new(mth('MULTIPLY_ADD', s[1], coat, .02), b_.inputs['Coat Roughness'])
    vt = N.new('ShaderNodeVectorTransform'); vt.vector_type = 'NORMAL'; vt.convert_from = 'OBJECT'; vt.convert_to = 'WORLD'; L.new(vm('NORMALIZE', nrm), vt.inputs[0]); L.new(vm('NORMALIZE', vt.outputs[0]), b_.inputs['Normal'])
for m_, lay in ((tan2, [('leather', 7.5, .85), ('wrinkle', 46, .35)]), (tan, [('leather', 7.5, .85)]), (blkl, [('leather', 8, 1.0)]), (seatm, [('leather', 16, 1.5), ('wrinkle', 34, 2.6)]), (matl, [('leather', 12, 1.2), ('quilt', 6.2, 1.0)])): tx(m_, lay)
tx(perf, [('perf', 9, 1.1), ('wrinkle', 34, 2.4)], gain=1.13)
tx(slate, [('plastic', 21, 2.3)], gain=1.15); tx(dashtop, [('plastic', 13, 1.2)]); tx(trimc, [('plastic', 17, 1.9)], gain=1.07); tx(blk, [('plastic', 9, 1.0)]); tx(satin, [('plastic', 6, .5)], ramt=.4, ao=0)
tx(cream, [('plastic', 6, 2.2)], col=.5, gain=1.07); tx(butt, [('plastic', 3.6, .9)], col=.4, gain=1.05, ramt=.4); tx(beige, [('plastic', 8, 1.0)], gain=1.03)
tx(headm, [('fabric', 15, 1.5)], gain=1.18, ramt=0); tx(carpet, [('carpet', 13, 1.3)], gain=1.25, ramt=0); tx(mat_floor, [('carpet', 13, 1.0)], ramt=0); tx(grille, [('grille', 6, 1.0)], gain=1.0, ao=0)
tx(silver, [('brushed', 9, .6)], gain=1.05, ramt=.35, ao=0); tx(gun, [('brushed', 7, .6)], ramt=.35, ao=0)
tx(piano, [('smudge', 15, 1.0)], col=0, ramt=.45, rmid=.12, coat=.40, ao=0); tx(wood, [('smudge', 15, 1.0), ('brushed', 12, .3)], col=0, ramt=.4, rmid=.12, coat=.3, ao=0)

for m_ in (slate, dashtop): bsdf(m_).inputs['Specular IOR Level'].default_value = 0   # no glare on the dash top
