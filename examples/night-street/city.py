# Night street in the rain, modelled from photos of wet Mumbai streets, lit office towers and views down from roofs. exec'd after key.py.
# Road runs along y, centre x=0, 1200 wide; hero tower stands at x<-900. Road z=0, hero roof z=ZT. Units cm.
import bmesh, random, numpy as np
IMP = Vector((-330, 0, 0)); ZT = 9000; R_ = random.Random(11); nr = np.random.default_rng(4) if 'np' in globals() else None
exec(open(os.path.join(HERE, 'lathe_src.txt'), encoding='utf8').read()); blk = dark; ink = dark
src = open(os.path.join(HERE, 'st_base.py'), encoding='utf8').read().replace('GZ = -94.0', 'GZ = 0.0')
if STAGE < 2: tx_real = tx; tx = lambda m, *a, **k: None; src = src.split('SPOT =')[0]+'\ndef wet(m, *a, **k): bsdf(m).inputs["Roughness"].default_value = .35\nfin = mat("TowerMetal", (.52, .54, .56), .35, metal=.8); whit = mat("TowerWhite", (.74, .74, .72), .6); dgry = mat("TowerDark", (.07, .075, .08), .5); pole = mat("PoleGrey", (.16, .17, .18), .45, metal=.6)'
exec(src); nr = np.random.default_rng(4)
exec(open(os.path.join(HERE, 'hatchback.py'), encoding='utf8').read())
POW = []                                             # radius of the power cut, one value node per glowing material
def glow(name, col, e, rand=0, off=0, blackout=True, base=(.3, .3, .3)):
    """glowing material. rand: brightness differs per instance; off: share of instances that are dark; the power cut runs outward from the impact"""
    m = mat(name, base, .6); N, L = nodes_of(m); b = bsdf(m); b.inputs['Emission Color'].default_value = (*col, 1); v = e
    if rand or off:
        oi = N_(m, 'ShaderNodeObjectInfo'); r = oi.outputs['Random']; v = mathn(m, 'MULTIPLY', mathn(m, 'MULTIPLY_ADD', mathn(m, 'FRACT', mathn(m, 'MULTIPLY', r, 7.31)), rand, 1-rand/2), e)
        if off: v = mathn(m, 'MULTIPLY', v, mathn(m, 'GREATER_THAN', r, off))
        mx = N_(m, 'ShaderNodeMix', data_type='RGBA'); L.new(mathn(m, 'GREATER_THAN', mathn(m, 'FRACT', mathn(m, 'MULTIPLY', r, 23.7)), .68), mx.inputs[0]); mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (.62, .80, 1, 1); L.new(mx.outputs[2], b.inputs['Emission Color'])
    if blackout: v = mathn(m, 'MULTIPLY', v, powered(m))
    if not isinstance(v, (int, float)): L.new(v, b.inputs['Emission Strength'])
    else: b.inputs['Emission Strength'].default_value = v
    return m
def powered(m):
    g = N_(m, 'ShaderNodeNewGeometry'); d = N_(m, 'ShaderNodeVectorMath', operation='DISTANCE'); d.inputs[1].default_value = IMP; m.node_tree.links.new(g.outputs['Position'], d.inputs[0]); q = N_(m, 'ShaderNodeValue'); q.outputs[0].default_value = -1; POW.append((m, q.outputs[0])); return mathn(m, 'GREATER_THAN', d.outputs['Value'], q.outputs[0])
def scatter(name, objs, pts, rot, scl_=None, idx=None, parent=None):
    """procedural instancing with geometry nodes: a cloud of points carries rotation, size and variant; the graphics card stores every variant only once"""
    c = bpy.data.collections.new(name+'Set')
    for i, o in enumerate(objs):
        o.name = f'{name}_{i:02d}'
        for cc in list(o.users_collection): cc.objects.unlink(o)
        c.objects.link(o); o.location = (0, 0, 0)
    n = len(pts); me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', np.asarray(pts, np.float32).ravel())
    a = me.attributes.new('rot', 'FLOAT_VECTOR', 'POINT'); r3 = np.zeros((n, 3), np.float32); rot = np.asarray(rot, np.float32); (r3.__setitem__((slice(None), 2), rot) if rot.ndim < 2 else r3.__setitem__(slice(None), rot)); a.data.foreach_set('vector', r3.ravel())
    s = np.ones((n, 3), np.float32) if scl_ is None else np.broadcast_to(np.asarray(scl_, np.float32).reshape(n, -1), (n, 3)).copy(); a = me.attributes.new('siz', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', s.ravel())
    a = me.attributes.new('idx', 'INT', 'POINT'); a.data.foreach_set('value', np.zeros(n, np.int32) if idx is None else np.asarray(idx, np.int32))
    o = link(bpy.data.objects.new(name, me), parent); g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links; gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = c; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    ip = N.new('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True; L.new(gi.outputs[0], ip.inputs['Points']); L.new(ci.outputs[0], ip.inputs['Instance'])
    def at(nm, ty): q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs[0].default_value = nm; return q.outputs[0]
    L.new(at('idx', 'INT'), ip.inputs['Instance Index']); er = N.new('FunctionNodeEulerToRotation'); L.new(at('rot', 'FLOAT_VECTOR'), er.inputs[0]); L.new(er.outputs[0], ip.inputs['Rotation']); L.new(at('siz', 'FLOAT_VECTOR'), ip.inputs['Scale']); L.new(ip.outputs[0], go.inputs[0])
    md = o.modifiers.new('GN', 'NODES'); md.node_group = g; return o
def alone(g, name): o = g.make(name, parent=None); return o

# ===== materials =====
room = glow('RoomWall', (1, .66, .34), 1.25, .9, .42, base=(.45, .40, .34)); ceil = glow('RoomLight', (1, .80, .55), 9, .8, .42); roomf = glow('RoomFloor', (.8, .45, .2), .35, .8, .42, base=(.2, .15, .1)); screen = glow('Screen', (.45, .70, 1), 4, .8, .5); furn = M_('Furniture', (.035, .028, .022), .6)
curt = glow('Curtain', (1, .52, .22), .55, .9, .40, base=(.45, .32, .22)); sodium = glow('Sodium', (1, .56, .20), 60); ledw = glow('LampLED', (1, .90, .76), 45); shoplit = glow('ShopLight', (1, .84, .62), 14, .5); shopw = glow('ShopWall', (1, .78, .50), 1.6, .8, base=(.5, .45, .35)); red_ = glow('Beacon', (1, .03, .01), 40)
SIG = [glow(f'NeonSign{i}', c, e) for i, (c, e) in enumerate((((1, .10, .05), 5), ((.06, .42, 1), 5), ((.08, 1, .45), 3.2), ((1, .55, .06), 4.5), ((1, .16, .50), 4.5)))]; sigw = glow('SignWhite', (1, .97, .9), 9)
wallA = [M_(f'Wall{i}', c, .82, 0, [('plaster', 900, 1.0)], dict(ramt=0, ao=0)) for i, c in enumerate(((.25, .235, .215), (.21, .225, .245), (.27, .165, .115), (.30, .295, .28)))]; slab = M_('Concrete', (.22, .22, .22), .62, 0, [('plaster', 420, 1.0)], dict(ramt=.2, ao=0)); alum = M_('Aluminium', (.30, .31, .33), .30, .9, [('brushed', 60, .15)], dict(ao=0, col=.3, ramt=.2)); railm = M_('RailBlack', (.03, .03, .033), .4, .5); acm = M_('ACunit', (.62, .62, .60), .5, 0, [('plastic', 30, .4)], dict(ao=0, col=.3)); shut = M_('Shutter', (.26, .29, .31), .42, .5)
cloths = [M_(f'Cloth{i}', c, .9) for i, c in enumerate(((.45, .06, .05), (.06, .16, .34), (.60, .54, .42), (.10, .30, .16)))]; leafp = M_('PlantLeaf', (.035, .09, .02), .5)
pane = bpy.data.materials.new('WindowPane'); pane.use_nodes = True; N, L = nodes_of(pane); N.clear(); o_ = N.new('ShaderNodeOutputMaterial'); tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (.78, .84, .84, 1); gl = N.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .02; fr_ = N.new('ShaderNodeFresnel'); fr_.inputs[0].default_value = 1.7; mx = N.new('ShaderNodeMixShader'); L.new(fr_.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o_.inputs[0])

# ===== facade modules, 300 wide x 360 high, outside = -y =====
MW, FH = 300, 360
def interior(g, x0, x1, z0, z1, dep, kind, R):
    g.raw(room, [(x0, dep, z0), (x1, dep, z0), (x1, dep, z1), (x0, dep, z1)], [(0, 1, 2, 3)]); g.raw(room, [(x0, 4, z0), (x0, dep, z0), (x0, dep, z1), (x0, 4, z1), (x1, 4, z0), (x1, dep, z0), (x1, dep, z1), (x1, 4, z1)], [(0, 1, 2, 3), (7, 6, 5, 4)])
    g.raw(roomf, [(x0, 4, z0), (x1, 4, z0), (x1, dep, z0), (x0, dep, z0)], [(0, 1, 2, 3)]); g.raw(room, [(x0, 4, z1), (x1, 4, z1), (x1, dep, z1), (x0, dep, z1)], [(3, 2, 1, 0)])
    if kind == 'office':
        for x in (x0+45, x1-105):
            for y in (50, 160): g.box(ceil, x, x+60, y, y+60, z1-5, z1-3)
        for x in (x0+25, x0+160): g.box(furn, x, x+110, 60, 125, z0+68, z0+73); g.box(furn, x+4, x+9, 60, 125, z0, z0+68); g.box(furn, x+100, x+105, 60, 125, z0, z0+68); g.box(furn, x+30, x+80, 86, 90, z0+80, z0+112); g.box(screen, x+32, x+78, 91, 92, z0+82, z0+110); g.box(furn, x+35, x+75, 135, 142, z0+45, z0+105)
        g.box(furn, x0+10, x0+70, dep-40, dep-2, z0, z0+190)
        for q in range(4): g.box(R.choice(cloths), x0+14, x0+66, dep-42, dep-38, z0+15+q*44, z0+45+q*44)
    else:
        g.box(ceil, (x0+x1)/2-12, (x0+x1)/2+12, dep*.5-12, dep*.5+12, z1-34, z1-14); g.box(furn, (x0+x1)/2-.6, (x0+x1)/2+.6, dep*.5-.6, dep*.5+.6, z1-14, z1)
        g.box(furn, x0+20, x0+95, dep-50, dep-4, z0, z0+185); g.box(furn, x1-120, x1-15, dep-90, dep-8, z0, z0+48); g.box(R.choice(cloths), x1-118, x1-17, dep-88, dep-10, z0+48, z0+60); g.box(furn, x0+130, x0+175, dep-3, dep-1, z0+130, z0+175)
def mod_office(k):
    g = Geo(); R = random.Random(k); g.box(slab, 0, MW, 0, 40, 0, 52); g.box(alum, 0, MW, -5, 2, 0, 50); g.box(alum, 0, MW, -9, 2, 48, 56); g.box(alum, 0, MW, -9, 4, 336, 346); g.box(slab, 0, MW, 0, 40, 346, 360); g.box(alum, 0, MW, -5, 2, 346, 360)
    for x in (0, 100, 200): g.box(alum, x-3, x+3, -16, 4, 0, FH)
    g.box(alum, 0, MW, -7, 3, 262, 267); g.raw(pane, [(0, -1, 56), (MW, -1, 56), (MW, -1, 336), (0, -1, 336)], [(0, 1, 2, 3)]); interior(g, 0, MW, 52, 340, 300, 'office', R)
    if k % 3 == 0: 
        for q in range(int(18+k*3)): g.box(whit, 4, 97+(k % 2)*100, 6, 9, 331-q*7, 332.2-q*7)
    if k % 3 == 1: g.box(curt, 104, 196, 5, 7, 58, 334)
    return alone(g, 'Office')
def mod_home(k, wall):
    g = Geo(); R = random.Random(k); a, b_, s, t = 55, 245, 92, 288; bal = k % 3 == 1
    if bal: s = 6
    for x0, x1, z0, z1 in ((0, a, 0, FH), (b_, MW, 0, FH), (a, b_, 0, s), (a, b_, t, FH)): g.box(wall, x0, x1, 0, 30, z0, z1)
    g.box(slab, 0, MW, -6, 0, 346, 360); g.box(slab, a-22, b_+22, -48, 0, t+14, t+22)                      # floor band, sunshade
    g.box(slab, a-8, b_+8, -10, 22, s-7, s); g.raw(pane, [(a, 20, s), (b_, 20, s), (b_, 20, t), (a, 20, t)], [(0, 1, 2, 3)]); interior(g, a-40, b_+40, max(0, s-85), t+30, 280, 'home', R)
    for q in (0, 1/3, 2/3, 1): x = a+(b_-a)*q; g.box(whit, x-3, x+3, 14, 24, s, t)
    for z in (s+2, t-3, t-60): g.box(whit, a, b_, 14, 24, z-3, z+3)
    w_ = (.30, .52, .18, .40)[k % 4]*(b_-a)
    for q in range(12): x = a+q*w_/12; g.box(curt, x, x+w_/12*.8, 27+(q % 2)*3, 29+(q % 2)*3, s, t-4)
    if bal:
        g.box(slab, a-40, b_+40, -110, 0, -12, 0)
        for q in range(27): x = a-36+q*(b_-a+72)/26; g.box(railm, x-1, x+1, -107, -105, 0, 96)
        for x in (a-38, b_+36): 
            for q in range(9): g.box(railm, x, x+2, -100+q*12, -98+q*12, 0, 96)
            g.box(railm, x-1, x+3, -108, 0, 95, 100)
        g.box(railm, a-40, b_+40, -109, -103, 95, 100); g.box(railm, a-36, b_+36, -60, -59, 215, 216)
        for q in range(5): x = a-20+q*46; c = R.choice(cloths); h = R.uniform(45, 85); g.raw(c, [(x, -60, 215), (x+34, -60, 215), (x+33, -57, 215-h), (x+2, -62, 215-h)], [(0, 1, 2, 3)])
        for x in (a-24, b_+10): 
            g.prism(cloths[0], [(x+9+10*math.cos(t_), -88+10*math.sin(t_)) for t_ in [i/8*math.tau for i in range(8)]], 0, 22)
            for q in range(40): c = Vector((x+9+R.gauss(0, 9), -88+R.gauss(0, 9), 38+R.gauss(0, 12))); d = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(.3, 1))).normalized()*9; e_ = d.orthogonal().normalized()*3; g.raw(leafp, [tuple(c-d), tuple(c+e_), tuple(c+d), tuple(c-e_)], [(0, 1, 2, 3)])
    else:
        for q in range(11): x = a+6+q*(b_-a-12)/10; g.box(railm, x-.8, x+.8, -9, -7, s, t)
        for q in range(4): z = s+12+q*(t-s-24)/3; g.box(railm, a, b_, -9.5, -6.5, z-1, z+1)
    if k % 2 == 0:                                                          # split AC unit with fan grille, bracket and pipe
        x = b_+8 if not bal else 6; x0, x1 = (212, 292) if not bal else (4, 48); g.box(acm, x0, x1, -44, -12, 24, 80); g.box(railm, x0+4, x0+8, -44, 0, 18, 24); g.box(railm, x1-8, x1-4, -44, 0, 18, 24); cx = x0+(x1-x0)*.36; g.prism
        for q in range(9): g.box(dark, x0+6, x0+(x1-x0)*.66, -45, -44, 30+q*5, 32.5+q*5)
        g.box(railm, x1-4, x1-1, -6, -3, 60, 360)
    g.box(railm, 14, 20, -10, -4, 0, FH)                                     # rain pipe
    for z in (60, 240): g.box(alum, 11, 23, -11, 0, z, z+5)
    return alone(g, 'Home')
def mod_shop(k):
    g = Geo(); R = random.Random(k); g.box(slab, 0, 14, -4, 30, 0, 420); g.box(slab, MW-14, MW, -4, 30, 0, 420); g.box(slab, 0, MW, 0, 30, 300, 420)
    if k % 4 == 3:
        for q in range(28): z = q*10; g.raw(shut, [(14, 6, z), (MW-14, 6, z), (MW-14, 2, z+5), (14, 2, z+5), (MW-14, 6, z+10), (14, 6, z+10)], [(0, 1, 2, 3), (3, 2, 4, 5)])
    else:
        x0, x1 = 14, MW-14; g.raw(shopw, [(x0, 260, 0), (x1, 260, 0), (x1, 260, 300), (x0, 260, 300), (x0, 0, 0), (x0, 0, 300), (x1, 0, 0), (x1, 0, 300)], [(0, 1, 2, 3), (4, 0, 3, 5), (1, 6, 7, 2), (3, 2, 7, 5), (4, 6, 1, 0)])
        for y in (60, 170): g.box(shoplit, x0+30, x1-30, y, y+9, 288, 291)
        for sx in (x0, x1-34):
            for q in range(5):
                g.box(furn, sx, sx+34, 40, 250, 40+q*46, 43+q*46)
                for i in range(12): yy = 44+i*17; g.box(R.choice(cloths+[whit, sil]), sx+4, sx+30, yy, yy+R.uniform(8, 14), 43+q*46, 43+q*46+R.uniform(14, 34))
        g.box(furn, x0+60, x1-60, 70, 110, 0, 92); g.box(whit, x0+58, x1-58, 68, 112, 92, 96)
        if k % 2: g.raw(pane, [(x0, 4, 0), (x1, 4, 0), (x1, 4, 292), (x0, 4, 292)], [(0, 1, 2, 3)]); [g.box(alum, x-2, x+2, 0, 8, 0, 292) for x in (x0+2, 110, 190, x1-2)]
        else: 
            c1, c2 = R.sample(cloths, 2)
            for q in range(10): xa = 8+q*28.4; g.raw(c1 if q % 2 else c2, [(xa, 0, 300), (xa+28.4, 0, 300), (xa+28.4, -120, 248), (xa, -120, 248), (xa+28.4, -120, 232), (xa, -120, 232)], [(0, 1, 2, 3), (3, 2, 4, 5)])
    g.box(dark, 8, MW-8, -14, 0, 312, 392); s_ = SIG[k % 5]; g.box(s_, 12, MW-12, -16, -13, 316, 320); g.box(s_, 12, MW-12, -16, -13, 384, 388)
    return alone(g, 'Shop')

# ===== buildings: name, side, y0, bays, floors, kind =====
B = [(-1, -2400, 14, 24, 'office'), (-1, 1920, 6, 12, 'home'), (-1, 3850, 9, 19, 'office'), (-1, 6700, 7, 9, 'home'), (-1, 9000, 12, 28, 'office'), (-1, 12800, 10, 16, 'home'), (-1, 16000, 12, 24, 'office'), (-1, 19800, 12, 17, 'home'),
     (1, -2400, 8, 13, 'home'), (1, 150, 9, 21, 'office'), (1, 2950, 7, 8, 'home'), (1, 5150, 6, 15, 'home'), (1, 7050, 11, 26, 'office'), (1, 10500, 9, 13, 'home'), (1, 13400, 12, 22, 'office'), (1, 17200, 12, 18, 'home')]
FX = 900; Pf = {'office': [], 'home': [], 'shop': []}; core = Geo(); roofpts = []
G0_ = 420                                                   # height of the shop floor
for bi, (sd, y0, nb, nf, kind) in enumerate(B):
    w = nb*MW; top = G0_+nf*FH if not (bi == 0) else ZT; nf = int(round((top-G0_)/FH)); top = G0_+nf*FH; D = 2000; xi = sd*(FX+305); xo = sd*(FX+D); wl = wallA[bi % 4]
    core.box(wl, xi, xo, y0, y0+w, 0, top); core.box(wl, sd*FX, xi, y0-12, y0, 0, top); core.box(wl, sd*FX, xi, y0+w, y0+w+12, 0, top); core.box(slab, sd*(FX+12), sd*(FX+D), y0, y0+w, top, top+12)
    if STAGE < 1:
        g = Geo(); g.box(wl, sd*FX, xi, y0, y0+w, 0, top)
        for f in range(nf):
            for b_ in range(nb):
                if (f*7+b_*3+bi) % 5 < 3: x = sd*(FX-2); ya = y0+b_*MW+50; za = G0_+f*FH+80; g.raw(room, [(x, ya, za), (x, ya+200, za), (x, ya+200, za+200), (x, ya, za+200)], [(0, 1, 2, 3)])
        g.make('PlainBlock')
    for b_ in range(nb):
        yb = y0+b_*MW if sd < 0 else y0+(b_+1)*MW; rz = math.pi/2 if sd < 0 else -math.pi/2
        Pf['shop'].append((sd*FX, yb, 0, rz, R_.randrange(8)))
        for f in range(nf): Pf[kind].append((sd*FX, yb, G0_+f*FH, rz, R_.randrange(6) if kind == 'office' else (bi % 2)*6+(b_*2+f % 2*3+bi) % 6))
    if bi: core.box(wl, sd*FX, sd*(FX+20), y0, y0+w, top, top+95); core.box(slab, sd*(FX-6), sd*(FX+26), y0, y0+w, top+95, top+103)
    for (a, b2) in ((y0, y0+20), (y0+w-20, y0+w)): core.box(wl, sd*FX, xo, a, b2, top, top+95)
    core.box(wl, sd*(FX+700), sd*(FX+1250), y0+w*.3, y0+w*.3+600, top, top+330); roofpts.append((sd, y0, w, top))
core.make('Cores')
# hero roof edge: a wet concrete parapet the key lies on
rg = Geo(); rg.box(slab, -FX-46, -FX, -2400, 1800, ZT+12-12, ZT+96); par = bev(alone(rg, 'Parapet'), 1.2, 3); PZ = ZT+110
ledge = M_('Ledge', (.30, .31, .325), .50, 0, [('plaster', 70, 1.0), ('asphalt', 34, .35)], dict(ramt=.3, ao=0)); STAGE >= 2 and wet(ledge, .45, .02, .03, (-930, 0, 1, 1, 0)); pg = Geo(); pg.box(ledge, -FX-52, -FX+6, -2400, -160, ZT+96, PZ); pg.box(ledge, -FX-52, -FX+6, -158.4, 150, ZT+96, PZ); pg.box(ledge, -FX-52, -FX+6, 151.6, 1800, ZT+96, PZ); bev(alone(pg, 'Coping'), 1.6, 4)
if STAGE >= 1:
    off = [mod_office(k) for k in range(6)]; hom = [mod_home(k, wallA[0 if k < 6 else 2]) for k in range(12)]; shp = [mod_shop(k) for k in range(8)]
    for nm, ob in (('office', off), ('home', hom), ('shop', shp)): q = np.array(Pf[nm]); scatter('F_'+nm, ob, q[:, :3], q[:, 3], idx=q[:, 4])

# ===== far skyline: cheap towers whose windows are drawn by the shader =====
def far_mat(i, lit, warm):
    m = mat(f'FarTower{i}', (.03, .035, .045), .35); N, L = nodes_of(m); b = bsdf(m); g = N_(m, 'ShaderNodeNewGeometry'); ps = N_(m, 'ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], ps.inputs[0]); ns = N_(m, 'ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], ns.inputs[0])
    side = mathn(m, 'GREATER_THAN', mathn(m, 'ABSOLUTE', ns.outputs[0]), .7); u = mathn(m, 'ADD', mathn(m, 'MULTIPLY', side, ps.outputs[1]), mathn(m, 'MULTIPLY', mathn(m, 'SUBTRACT', 1, side), ps.outputs[0])); U = mathn(m, 'DIVIDE', u, 330); Z = mathn(m, 'DIVIDE', ps.outputs[2], 360)
    c = N_(m, 'ShaderNodeCombineXYZ'); L.new(mathn(m, 'FLOOR', U), c.inputs[0]); L.new(mathn(m, 'FLOOR', Z), c.inputs[1]); L.new(side, c.inputs[2]); wn = N_(m, 'ShaderNodeTexWhiteNoise', noise_dimensions='3D'); L.new(c.outputs[0], wn.inputs['Vector'])
    fu, fz = mathn(m, 'FRACT', U), mathn(m, 'FRACT', Z); win = mathn(m, 'MULTIPLY', mathn(m, 'MULTIPLY', mathn(m, 'GREATER_THAN', fu, .14), mathn(m, 'LESS_THAN', fu, .86)), mathn(m, 'MULTIPLY', mathn(m, 'GREATER_THAN', fz, .25), mathn(m, 'LESS_THAN', fz, .84)))
    on_ = mathn(m, 'MULTIPLY', mathn(m, 'GREATER_THAN', wn.outputs['Value'], 1-lit), mathn(m, 'LESS_THAN', mathn(m, 'ABSOLUTE', ns.outputs[2]), .5)); cs = N_(m, 'ShaderNodeSeparateColor'); L.new(wn.outputs['Color'], cs.inputs[0]); mx = N_(m, 'ShaderNodeMix', data_type='RGBA'); L.new(mathn(m, 'GREATER_THAN', cs.outputs[1], warm), mx.inputs[0]); mx.inputs[6].default_value = (1, .60, .27, 1); mx.inputs[7].default_value = (.60, .82, 1, 1); L.new(mx.outputs[2], b.inputs['Emission Color'])
    L.new(mathn(m, 'MULTIPLY', mathn(m, 'MULTIPLY', mathn(m, 'MULTIPLY', win, on_), mathn(m, 'MULTIPLY_ADD', cs.outputs[0], 2.6, .5)), powered(m)), b.inputs['Emission Strength']); return m
FT = [far_mat(0, .42, .75), far_mat(1, .30, .5), far_mat(2, .55, .85)]
g = Geo()
def ftower(x, y, a, b_, h, m):
    g.box(m, x-a, x+a, y-b_, y+b_, 0, h*.72); g.box(m, x-a*.82, x+a*.82, y-b_*.82, y+b_*.82, h*.72, h); g.box(dgry, x-a*.5, x+a*.5, y-b_*.5, y+b_*.5, h, h+500); g.box(pole, x-14, x+14, y-14, y+14, h+500, h+1900); g.box(red_, x-22, x+22, y-22, y+22, h+1900, h+1945)
    for q in (-1, 1): g.box(alum, x+q*a-20, x+q*a+20, y-b_-20, y-b_+20, 0, h*.72)
for i in range(95 if STAGE >= 1 else 26):
    x, y = R_.uniform(-16000, 34000), R_.uniform(-14000, 60000)
    if abs(x) < 5200 and y < 24000: x = math.copysign(5200+abs(x)*.6, x)
    if abs(x) < 1800: x = math.copysign(1800+abs(x), x)
    ftower(x, y, R_.uniform(700, 1500), R_.uniform(700, 1500), R_.choice((1, 1, 1.5, 2))*R_.uniform(4500, 11500), R_.choice(FT))
ftower(0, 40000, 2300, 1800, 26000, FT[2]); ftower(3600, 9000, 1100, 1300, 15500, FT[0]); ftower(4300, 1500, 1200, 1200, 12500, FT[1]); ftower(5600, -3500, 1400, 1100, 16500, FT[2]); g.make('Skyline')

# ===== road =====
road = M_('Asphalt', (.060, .060, .064), .62)
if STAGE >= 2:
    tx(road, [('asphalt', 60, .8)], gain=1.5, ramt=.5, rmid=.7, ao=0); exec(compile("wet(road, .30, .05, .0042, (IMP.x+10, 40, 250, 330, .24))", 'w', 'exec'))
else: bsdf(road).inputs['Roughness'].default_value = .30
rpaint = M_('RoadPaint', (.62, .62, .58), .5); rtyel = M_('KerbYellow', (.62, .38, .03), .5); pav = M_('Pavers', (.30, .25, .215), .6)
if STAGE >= 2: tx(rpaint, [('asphalt', 90, .6)], col=.5, gain=1.35, ramt=.3, rmid=.7, ao=0); wet(rpaint, .7); tx(rtyel, [('plaster', 260, 1.0)], ao=0); tx(pav, [('pavers', 320, 1.0)], gain=1.25, ramt=.3, ao=0); wet(pav, .55, -.02)
g = Geo(); Y0, Y1 = -9000, 60000; g.box(road, -600, 600, Y0, Y1, -20, 0); g.box(dgry, -90000, -901, Y0*3, 90000, -30, -2); g.box(dgry, 901, 90000, Y0*3, 90000, -30, -2)
for x in (-200, 200):
    for i in range(110): g.box(rpaint, x-6, x+6, Y0+i*600+150, Y0+i*600+450, 0, .3)
for x in (-575, 575): g.box(rpaint, x-5, x+5, Y0, Y1, 0, .3)
for i in range(16): g.box(rpaint, -560+i*72, -520+i*72, 760, 1120, 0, .35)
g.box(rpaint, -560, 560, 690, 720, 0, .35)
for s in (-1, 1): g.box(pav, s*600, s*902, Y0, Y1, -20, 14)
for s in (-1, 1):
    for i in range(300): g.box(rtyel if i % 2 else dgry, s*594, s*612, -3000+i*100, -3000+i*100+98, -5, 16)
g.make('Road')
drain = lathe('Manhole', [(33, -.6), (33, .15), (31, .35), (29, .1), (0.5, .1)], M_('CastIron', (.05, .048, .045), .45, .8, [('plastic', 6, .9)], dict(ao=0)), None, (-215, 95, .1)); 
g = Geo(); [g.box(M_('CastIron2', (.05, .048, .045), .45, .8) if (i, j) == (-4, -4) else g.mats[0], -215+i*6.4-1.9, -215+i*6.4+1.9, 95+j*6.4-1.9, 95+j*6.4+1.9, 0, .55) for i in range(-4, 5) for j in range(-4, 5) if math.hypot(i, j) < 4.4 or (i, j) == (-4, -4)]; g.make('ManholeStuds')

# ===== lamps =====
def lamp_post():
    g = Geo(); rd = lambda r: [(r*math.cos(a), r*math.sin(a)) for a in [i/12*math.tau for i in range(12)]]; g.prism(pole, rd(14), 0, 60); g.prism(pole, rd(9), 60, 760, rd(6)); P = [(0, 760), (-22, 830), (-80, 868), (-190, 880)]
    for (x0, z0), (x1, z1) in zip(P, P[1:]): g.raw(pole, [(x0, -4, z0-4), (x0, 4, z0-4), (x0, 4, z0+4), (x0, -4, z0+4), (x1, -4, z1-4), (x1, 4, z1-4), (x1, 4, z1+4), (x1, -4, z1+4)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    g.box(dgry, -265, -180, -15, 15, 872, 888); g.box(sodium, -258, -188, -11, 11, 868, 872); return alone(g, 'LampPost')
LP = [(s*(640), y+(0 if s < 0 else 900), 14, 0 if s > 0 else math.pi) for s in (-1, 1) for y in range(-3600, 24000, 1800)]
if STAGE < 1: LP = LP[2:4]+LP[18:20]
q = np.array(LP); scatter('Lamps', [lamp_post()], q[:, :3], q[:, 3]); LAMPS = []
for x, y, z, r in LP:
    if -2000 < y < 4200:
        l = light('LampGlow', 'SPOT', (x-math.copysign(222, x), y, 875), (x-math.copysign(260, x), y, 0), 2.6e6, (1, .60, .26)); l.data.spot_size = 2.5; l.data.spot_blend = .8; l.data.shadow_soft_size = 14; LAMPS.append(l)

# ===== cars =====
def cset(i): return dict(head=glow(f'Head{i}', (1, .93, .80), 60), drl=glow(f'Drl{i}', (.9, .95, 1), 10), amber=glow(f'Amb{i}', (1, .35, .02), .0), tail=glow(f'Tail{i}', (1, .015, .008), 14, base=(.3, .01, .01)))
HE = dict(head=glow('HeroHead', (1, .94, .84), 0, blackout=False, base=(.5, .5, .5)), drl=glow('HeroDrl', (.88, .94, 1), 0, blackout=False, base=(.4, .4, .4)), amber=glow('HeroAmber', (1, .32, .015), 0, blackout=False, base=(.5, .2, .03)), tail=glow('HeroTail', (1, .015, .008), 0, blackout=False, base=(.3, .01, .01)))
def carpaint_(n, c, metal=0):
    m = mat(n, c, .30, metal=metal, coat=1)
    if STAGE >= 2:                                      # rain beads on the paint
        N, L = nodes_of(m); v = N_(m, 'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = .55; tc = N_(m, 'ShaderNodeTexCoord'); L.new(tc.outputs['Object'], v.inputs['Vector']); r = N_(m, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); r.inputs[1].default_value = .42; r.inputs[2].default_value = .22; L.new(v.outputs['Distance'], r.inputs[0]); bp = N_(m, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = .55; bp.inputs['Distance'].default_value = .25; L.new(r.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], bsdf(m).inputs['Coat Normal']); L.new(bp.outputs[0], bsdf(m).inputs['Normal'])
    return m
hero = carbody(carpaint_('PaintWhite', (.74, .74, .73)), HE, 'Hero'); hero.location = (IMP.x+62, 205, 0); hero.rotation_euler = (0, 0, math.radians(-7))
def joined(c, name):
    obs = [o for o in c.children_recursive if o.type in ('MESH', 'CURVE', 'FONT')]; dg = bpy.context.evaluated_depsgraph_get(); V = []; me = bpy.data.meshes.new(name); bm = bmesh.new()
    for o in obs:
        ev = o.evaluated_get(dg); m_ = ev.to_mesh(); base = len(me.materials); mp = {}
        for i, mt in enumerate(o.data.materials):
            if mt.name not in me.materials: me.materials.append(mt)
            mp[i] = list(me.materials.keys()).index(mt.name)
        n0 = len(bm.faces); m_.transform(o.matrix_world); bm.from_mesh(m_); bm.faces.ensure_lookup_table()
        for f in bm.faces[n0:]: f.material_index = mp.get(f.material_index, 0)
        ev.to_mesh_clear()
    bm.to_mesh(me); bm.free()
    for o in obs+[q for q in c.children_recursive if q.type == 'EMPTY']+[c]: bpy.data.objects.remove(o)
    return link(bpy.data.objects.new(name, me))
if STAGE >= 1:
    cs_ = cset(0); CV = []
    for i, (c, mt) in enumerate((((.50, .52, .54), .8), ((.32, .012, .012), 0), ((.02, .05, .16), .5), ((.012, .012, .013), .3))): cb = carbody(carpaint_(f'Paint{i}', c, mt), cs_, f'Tr{i}'); bpy.context.view_layer.update(); CV.append(joined(cb, f'Traffic{i}'))
    TR = []
    for lane, x, d, ys in ((0, -100, -1, range(1300, 24000, 1050)), (1, 330, 1, range(-3800, 24000, 980)), (2, 105, 1, range(-3300, 24000, 1300))):
        mv = empty(f'Traffic{lane}Mover'); pts = [(x+R_.uniform(-18, 18), y+R_.uniform(-260, 260), 0) for y in ys]; scatter(f'Traffic{lane}Lane', [link(bpy.data.objects.new('t', c.data)) for c in CV], pts, [0 if d < 0 else math.pi]*len(pts), idx=[R_.randrange(4) for _ in pts], parent=mv); TR.append((mv, d))
    for c in CV: bpy.data.objects.remove(c)

# ===== roof kit, trees, stones, puddle rings: all instanced =====
if STAGE >= 1:
    g = Geo(); g.box(acm, 0, 220, 0, 120, 20, 190); [g.box(dark, 8, 212, -1, 0, 30+i*8, 34+i*8) for i in range(19)]; g.box(railm, 0, 10, 0, 120, 0, 20); g.box(railm, 210, 220, 0, 120, 0, 20)
    for cx in (55, 165): g.prism(dark, [(cx+46*math.cos(a), 60+46*math.sin(a)) for a in [i/20*math.tau for i in range(20)]], 190, 200); [g.box(alum, cx-46, cx+46, 60+q*11-1, 60+q*11+1, 200, 202) for q in range(-4, 5)]
    rac = alone(g, 'RoofAC'); g = Geo(); g.prism(M_('Tank', (.02, .02, .022), .45), [(90*math.cos(a), 90*math.sin(a)) for a in [i/28*math.tau for i in range(28)]], 60, 260); g.prism(g.mats[0], [(90*math.cos(a), 90*math.sin(a)) for a in [i/28*math.tau for i in range(28)]], 260, 300, [(25*math.cos(a), 25*math.sin(a)) for a in [i/28*math.tau for i in range(28)]]); [g.box(slab, x-9, x+9, y-9, y+9, 0, 60) for x in (-55, 55) for y in (-55, 55)]; tk = alone(g, 'RoofTank')
    g = Geo(); g.box(pole, -3, 3, -3, 3, 0, 420); [g.box(pole, -90, 90, -1, 1, 300+i*26, 302+i*26) for i in range(4)]; g.box(red_, -9, 9, -9, 9, 420, 440); an = alone(g, 'RoofMast')
    pts = []; rt = []; ix = []
    for sd, y0, w, top in roofpts:
        for i in range(int(w//420)): pts.append((sd*(FX+R_.uniform(260, 600)) if sd > 0 else sd*(FX+R_.uniform(480, 800)), y0+200+i*420, top+12)); rt.append(R_.choice((0, math.pi/2))); ix.append(R_.choice((0, 0, 1)))
        pts.append((sd*(FX+950), y0+w*.3+300, top+330)); rt.append(0); ix.append(2)
    scatter('RoofKit', [rac, tk, an], pts, rt, idx=ix)
    exec(open(os.path.join(HERE, 'st_tree.py'), encoding='utf8').read().replace('nleaf=34000', 'nleaf=22000')); tob = []
    for me_, *_ in TREES: tob.append(link(bpy.data.objects.new('T', me_)))
    pts = [(s*755, y+R_.uniform(-80, 80), 14) for s in (-1, 1) for y in range(500, 22000, 900)]; scatter('Trees', tob, pts, [R_.uniform(0, 6.28) for _ in pts], [R_.uniform(.55, .8) for _ in pts], [R_.randrange(4) for _ in pts])
    st_ = []
    for k in range(5):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.5)
        for v in bm.verts: v.co *= 1+R_.gauss(0, .10); v.co.z *= .62
        me_ = bpy.data.meshes.new('Stone'); bm.to_mesh(me_); bm.free(); me_.materials.append(M_(f'Stone{k}', (.10+.03*k, .095+.028*k, .09+.025*k), .45)); st_.append(link(bpy.data.objects.new('Stone', me_)))
    n = 2400; rr__ = 6+170*nr.random(n)**.75; aa = nr.random(n)*math.tau; pts = np.stack([IMP.x+rr__*np.cos(aa), rr__*np.sin(aa), np.full(n, .05)], 1); scatter('Grit', st_, pts, nr.random((n, 3))*6.28, .10+.42*nr.random(n)**3.5, nr.integers(0, 5, n))
    tg = [text('ShopName', t_, 50, (0, 0, 0), sigw, None, 'bahnschrift.ttf', ext=1) for t_ in ()]
    NM = ['CHAI POINT', 'SWEETS', 'MEDICAL', 'BOOKS', 'TAILOR', 'MOBILE', 'CAFE', 'OPTICAL', 'BAKERY', 'JUICE BAR']
    for x, y, z, rz, k in Pf['shop']:
        if y < 9000 and y > -900: a = math.cos(rz), math.sin(rz); text('ShopName', R_.choice(NM), 40, (x+(-x/abs(x))*15.5, y+(150 if x < 0 else -150), 351), sigw, None, 'bahnschrift.ttf', rot=(math.pi/2, 0, rz), ext=.8)
    print('INSTANCED')
