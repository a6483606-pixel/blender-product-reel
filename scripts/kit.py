# Building kit for product reels. In scene.py:  from kit import *
# Units: 1 Blender unit = 1 cm. x right, y away from the camera, z up.
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
HERE_TX = os.path.join(HERE, 'tex')
AO_D = 5.0          # how far ambient occlusion looks, in cm
XRAY = []           # value nodes of materials made with xray=True (0 = solid, 1 = glass)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def find_font(name):
    if os.path.isabs(name): return name if os.path.exists(name) else None
    for d in ('C:/Windows/Fonts', '/System/Library/Fonts/Supplemental', '/Library/Fonts', '/usr/share/fonts/truetype/msttcorefonts', '/usr/share/fonts/truetype/dejavu'):
        for n in (name, name.capitalize(), {'arial.ttf': 'Arial.ttf', 'arialbd.ttf': 'Arial Bold.ttf'}.get(name, name), 'DejaVuSans.ttf'):
            if os.path.exists(os.path.join(d, n)): return os.path.join(d, n)

KIND = 'BEZIER'; PENDING = []
def interp(kind):
    """how keys added from now on move to the next key: 'BEZIER' (eased), 'LINEAR' or 'CONSTANT' (hard switch).
    Blender ignores its own preference for keys added by scripts, so insert() remembers the choice and save() applies it."""
    global KIND; KIND = kind
def insert(thing, path, fr, idx=-1):
    """keyframe_insert that respects interp(); works on objects, lights, cameras and node sockets"""
    thing.keyframe_insert(path, index=idx, frame=fr)
    if KIND != 'BEZIER':
        try: full = thing.path_from_id(path)
        except ValueError: full = path
        PENDING.append((thing.id_data, full, idx, fr, KIND))
def fcurves(idb):
    a = idb.animation_data and idb.animation_data.action
    if not a: return []
    if hasattr(a, 'layers') and len(a.layers): return [f for l in a.layers for st in l.strips for b in st.channelbags for f in b.fcurves]
    return list(a.fcurves)
def apply_interp():
    cache = {}
    for idb, path, idx, fr, kind in PENDING:
        for f in cache.setdefault((idb.name, idb.bl_rna.identifier, idb.as_pointer()), fcurves(idb)):
            if f.data_path == path and idx in (-1, f.array_index):
                for k in f.keyframe_points:
                    if abs(k.co[0]-fr) < .01: k.interpolation = kind
    PENDING.clear()

def link(o, parent=None):
    sc.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def mesh(name, v, f, mat=None, smooth=35, parent=None):
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); m.validate(); m.update()
    import bmesh
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free()
    if smooth:
        m.shade_smooth()
        m.set_sharp_from_angle(angle=math.radians(smooth))
    if mat: m.materials.append(mat)
    return link(bpy.data.objects.new(name, m), parent)

def rr(w, h, r, n=8):
    """rounded rect, counter-clockwise, r = one radius or (tr, tl, bl, br)"""
    if not hasattr(r, '__len__'): r = (r,)*4
    out = []
    for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = max(min(r[k], w/2, h/2), 1e-4)
        cx, cz = sx*(w/2-q), sz*(h/2-q)
        for i in range(n+1):
            a = math.pi/2*(k + i/n)
            out.append((cx+q*math.cos(a), cz+q*math.sin(a)))
    return out

def loft(name, rings, mat, cap0=False, cap1=True, loc=(0, 0, 0), smooth=40, parent=None):
    """rings: list of (w, h, r, y[, cx, cz])"""
    v, f = [], []
    n = None; seg_ = 30 if any(not hasattr(g[2], "__len__") and g[2] > .46*min(g[0], g[1]) and g[0] == g[1] and g[0] > 1 for g in rings) else 8   # true circles get more segments
    for g in rings:
        p = rr(g[0], g[1], g[2], seg_); n = len(p)
        cx, cz = (g[4], g[5]) if len(g) > 4 else (0, 0)
        v += [(x+cx, g[3], z+cz) for x, z in p]
    for k in range(len(rings)-1):
        for i in range(n):
            j = (i+1) % n
            f.append((k*n+i, k*n+j, (k+1)*n+j, (k+1)*n+i))
    if cap0: f.append(tuple(range(n)))
    if cap1: f.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
    o = mesh(name, v, f, mat, smooth, parent); o.location = loc
    return o

def box(name, size, loc, mat, bevel=0.0, parent=None, rot=(0, 0, 0), seg=3):
    x, y, z = [s/2 for s in size]
    v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh(name, v, f, mat, 0 if not bevel else 60, parent)
    o.location = loc; o.rotation_euler = rot
    if bevel:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg
    return o

def tube(name, pts, r, mat, cyclic=False, parent=None, loc=(0, 0, 0), smooth=False):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = 3; c.use_fill_caps = True
    s = c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    s.use_cyclic_u = cyclic; s.use_smooth = True
    c.materials.append(mat)
    o = link(bpy.data.objects.new(name, c), parent); o.location = loc
    return o

def text(name, body, size, loc, mat, parent=None, font='arial.ttf', align='CENTER', rot=(math.pi/2, 0, 0), ext=0.0):
    c = bpy.data.curves.new(name, 'FONT'); c.body = body; c.size = size; c.align_x = align; c.align_y = 'CENTER'; c.extrude = ext
    f_ = find_font(font)
    if f_: c.font = bpy.data.fonts.load(f_, check_existing=True)     # else Blender's built-in font
    c.materials.append(mat)
    o = link(bpy.data.objects.new(name, c), parent); o.location = loc; o.rotation_euler = rot
    return o

def disc(name, r, y0, y1, mat, loc, parent=None, bevel=0.05):
    return loft(name, [(2*r, 2*r, r, y1), (2*r, 2*r, r, y0+bevel), (2*r-2*bevel, 2*r-2*bevel, r, y0)], mat, True, True, loc, parent=parent)

def key(o, path, val, fr, idx=-1):
    if '.' in path or '[' in path: raise ValueError
    if idx >= 0: getattr(o, path)[idx] = val
    else: setattr(o, path, val)
    insert(o, path, fr, idx)

def mat(name, col, rough=0.5, metal=0, spec=0.5, coat=0, bump=None, emit=0, xray=False, sheen=0, vary=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal; b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.05
    b.inputs['Emission Color'].default_value = (*col, 1)
    if emit:
        b.inputs['Emission Strength'].default_value = emit
    tc = N.new('ShaderNodeTexCoord')
    if bump:
        kind, scale, strength, dist = bump
        if kind == 'leather':
            t = N.new('ShaderNodeTexVoronoi'); t.feature = 'SMOOTH_F1'; t.inputs['Scale'].default_value = scale
            sock = t.outputs['Distance']
        elif kind == 'layers':
            t = N.new('ShaderNodeTexWave'); t.bands_direction = 'Z'; t.inputs['Scale'].default_value = scale
            t.inputs['Distortion'].default_value = 0.4; t.inputs['Detail Scale'].default_value = 3
            sock = t.outputs['Color']
        else:
            t = N.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 5
            sock = t.outputs[0]
        L.new(tc.outputs['Object'], t.inputs['Vector'])
        bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = dist
        L.new(sock, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    if vary:
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.35; n.inputs['Detail'].default_value = 6
        L.new(tc.outputs['Object'], n.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = rough-vary; mr.inputs['To Max'].default_value = rough+vary
        L.new(n.outputs[0], mr.inputs['Value']); L.new(mr.outputs[0], b.inputs['Roughness'])
    if xray:
        v = N.new('ShaderNodeValue'); v.name = 'XRAY'; v.outputs[0].default_value = 0; XRAY.append((m, v))
        lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
        pw = N.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.5
        L.new(lw.outputs['Facing'], pw.inputs[0])
        ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY_ADD'; ml.inputs[1].default_value = 0.5; ml.inputs[2].default_value = 0.004
        L.new(pw.outputs[0], ml.inputs[0])
        tr = N.new('ShaderNodeBsdfTransparent'); em = N.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (0.03, 0.42, 1, 1); em.inputs['Strength'].default_value = 1.1
        gm = N.new('ShaderNodeMixShader'); L.new(ml.outputs[0], gm.inputs[0]); L.new(tr.outputs[0], gm.inputs[1]); L.new(em.outputs[0], gm.inputs[2])
        mx = N.new('ShaderNodeMixShader'); L.new(v.outputs[0], mx.inputs[0]); L.new(b.outputs[0], mx.inputs[1]); L.new(gm.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs['Surface'])
    m['p'] = 1
    return m

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def key_emit(m, val, fr):
    s = bsdf(m).inputs['Emission Strength']; s.default_value = val; insert(s, 'default_value', fr)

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

def tximg(f):
    if not os.path.exists(os.path.join(HERE_TX, f)): raise FileNotFoundError(f'tex/{f} is missing: run  python reel.py textures')
    p_ = os.path.join(HERE_TX, f); im = bpy.data.images.get(f) or bpy.data.images.load(p_); im.name = f; im.colorspace_settings.name = 'Non-Color'
    if not im.packed_file: im.pack()
    return im

def tx(m, layers, col=1.0, gain=1.1, rough=None, ramt=.6, coat=None, rmid=.5, ao=.8):
    """real colour/roughness/normal texture sets, projected from three sides so no UVs are needed; also adds ambient occlusion"""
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

def light(nm, kind, loc, target, energy, col, size=10, sy=None):
    d = bpy.data.lights.new(nm, kind); d.energy = energy; d.color = col
    if kind == 'AREA': d.shape = 'RECTANGLE'; d.size = size; d.size_y = sy or size
    o = link(bpy.data.objects.new(nm, d)); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def cam(nm, start_f, lens, fst, keys):
    """keys: (frame, pos, target, focusdist or None)"""
    d = bpy.data.cameras.new(nm); d.lens = lens; d.sensor_fit = 'VERTICAL'; d.sensor_height = 36; d.clip_end = 50000; d.clip_start = .1
    d.dof.use_dof = True; d.dof.aperture_fstop = fst/100
    o = link(bpy.data.objects.new(nm, d)); o.rotation_mode = 'QUATERNION'; pq = None
    for k in keys:
        fr, p, t = k[:3]; p, t = Vector(p), Vector(t)
        q = (t-p).to_track_quat('-Z', 'Y')
        if pq and pq.dot(q) < 0: q.negate()
        pq = q
        o.location = p; o.rotation_quaternion = q; d.dof.focus_distance = k[3] if len(k) > 3 else (t-p).length
        if len(k) > 4: d.lens = k[4]
        insert(o, 'location', fr); insert(o, 'rotation_quaternion', fr); insert(d.dof, 'focus_distance', fr); insert(d, 'lens', fr)
    mk = sc.timeline_markers.new(nm, frame=start_f); mk.camera = o; return o

def air(name, a, b, dens, aniso=.6, col=(1, .95, .88), shots=((1, False),)):
    """box of thin haze from corner a to corner b, so light beams become visible. dens ~1e-5..1e-4 per unit for street-size scenes, 1e-3..1e-2 for a table-top"""
    m = bpy.data.materials.new(name); m.use_nodes = True; N_a, L_a = m.node_tree.nodes, m.node_tree.links; N_a.clear(); o_ = N_a.new('ShaderNodeOutputMaterial'); v = N_a.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = dens; v.inputs['Anisotropy'].default_value = aniso; v.inputs['Color'].default_value = (*col, 1); L_a.new(v.outputs[0], o_.inputs['Volume'])
    x0, y0, z0 = a; x1, y1, z1 = b; o = mesh(name, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, 0)
    for fr, h in shots: o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
    o.display_type = 'BOUNDS'; return o

# ---------- shots ----------
def setup(end, fps=30, w=1080, h=1920):
    """call first: frame range, size, Cycles and colour settings"""
    sc.frame_start, sc.frame_end = 1, end; r = sc.render; r.fps = fps; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = w, h
    r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True; r.image_settings.file_format = 'PNG'
    cy = sc.cycles; cy.device = 'GPU'; cy.samples = 64; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.use_denoising = True
    cy.max_bounces = 6; cy.transparent_max_bounces = 24; cy.sample_clamp_indirect = 4; cy.caustics_reflective = cy.caustics_refractive = False
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError: pass

def show(objs, *spans):
    """objs exist only during the given (first, last) frame spans. Keys the render and the viewport, so both agree."""
    for o in (objs if hasattr(objs, '__iter__') else [objs]):
        seq = {1: True}
        for a_, b_ in spans: seq[a_] = False; seq.setdefault(b_+1, True)
        for fr, h in sorted(seq.items()):
            o.hide_render = h; o.keyframe_insert('hide_render', frame=fr); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=fr)

def on(lamp, energy, *spans):
    """lamp shines only during the given frame spans"""
    interp('CONSTANT'); seq = {1: 0}
    for a_, b_ in spans: seq[a_] = energy; seq.setdefault(b_+1, 0)
    for fr, e in sorted(seq.items()): key(lamp.data, 'energy', e, fr)
    interp('BEZIER')

def only_light(lamps, objs):
    """light linking: these lamps touch only these objects (a rim light that must not flood the background)"""
    c = bpy.data.collections.new('Only_'+lamps[0].name)
    for o in objs: c.objects.link(o)
    for l in lamps: l.light_linking.receiver_collection = c

def move(o, fr, loc=None, rot=None, scale=None):
    """rot in degrees"""
    if loc is not None: o.location = loc; insert(o, 'location', fr)
    if rot is not None: o.rotation_euler = [math.radians(q) for q in rot]; insert(o, 'rotation_euler', fr)
    if scale is not None: o.scale = (scale,)*3 if isinstance(scale, (int, float)) else scale; insert(o, 'scale', fr)

def glass(amount, fr):
    """every xray material: 0 = solid, 1 = see-through with glowing edges"""
    for m, v in XRAY: v.outputs[0].default_value = amount; insert(v.outputs[0], 'default_value', fr)

def world(col=(.8, .85, .9), strength=.5, hdri=None, rot=0):
    w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links
    bg = next(n for n in N if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (*col, 1); bg.inputs[1].default_value = strength
    if hdri:
        t = N.new('ShaderNodeTexEnvironment'); t.image = bpy.data.images.load(os.path.join(HERE, hdri)); t.image.pack()
        tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(rot)-math.pi/2)
        L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], t.inputs[0]); L.new(t.outputs[0], bg.inputs[0])
    return bg

def mirror_floor(z, size=30, tint=(.5, .6, .68), rough=.045):
    """dark planar mirror: a true ray-traced reflection under a floating product"""
    m = bpy.data.materials.new('MirrorFloor'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; N.clear()
    g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Color'].default_value = (*tint, 1); g.inputs['Roughness'].default_value = rough; L.new(g.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    return mesh('MirrorFloor', [(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], [(0, 1, 2, 3)], m, 0)

def backdrop(m, depth=12, width=80, r=6, front=-30, height=40, floor=0):
    """seamless studio sweep"""
    p = [(front, 0), (depth-r, 0)]+[(depth-r+r*math.sin(t/12*math.pi/2), r-r*math.cos(t/12*math.pi/2)) for t in range(1, 13)]+[(depth, height)]
    return mesh('Backdrop', [(x, y, floor+z) for y, z in p for x in (-width/2, width/2)], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(p)-1)], m, 60)

def save(name='scene.blend'):
    """call last"""
    apply_interp()
    marks = sorted(sc.timeline_markers, key=lambda k: k.frame); assert marks and marks[0].frame == 1, 'the first cam() must start at frame 1'
    sc.camera = marks[0].camera; sc.frame_set(1); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, name))

# ---------- big scenes: thousands of copies, lit windows ----------
def scatter(name, objs, pts, rot=0, size=1, idx=None, parent=None):
    """procedural instancing (geometry nodes): one point per copy, the graphics card keeps each variant only once.
    objs: the variants, they leave the scene. pts: n x 3. rot: z angle per copy or n x 3. size: per copy. idx: which variant (default random)."""
    import numpy as np
    c = bpy.data.collections.new(name+'Set')
    for i, o in enumerate(objs):
        o.name = f'{name}_{i:02d}'                       # the variant order follows the names
        for q in list(o.users_collection): q.objects.unlink(o)
        c.objects.link(o); o.location = (0, 0, 0)
    pts = np.asarray(pts, np.float32).reshape(-1, 3); n = len(pts); me = bpy.data.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', pts.ravel())
    r = np.zeros((n, 3), np.float32); rot = np.asarray(rot, np.float32)
    if rot.ndim == 2: r[:] = rot
    else: r[:, 2] = rot
    s = np.asarray(size, np.float32); s = np.broadcast_to(s.reshape(n, -1) if s.ndim else s, (n, 3)).copy()
    for nm, v in (('rot', r), ('siz', s)): me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', v.ravel())
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', np.random.default_rng(1).integers(0, len(objs), n).astype(np.int32) if idx is None else np.asarray(idx, np.int32))
    o = link(bpy.data.objects.new(name, me), parent); g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    for io in ('INPUT', 'OUTPUT'): g.interface.new_socket('Geometry', in_out=io, socket_type='NodeSocketGeometry')
    N, L = g.nodes, g.links; gi, go, ci, ip = (N.new(k) for k in ('NodeGroupInput', 'NodeGroupOutput', 'GeometryNodeCollectionInfo', 'GeometryNodeInstanceOnPoints'))
    ci.inputs['Collection'].default_value = c; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; ip.inputs['Pick Instance'].default_value = True
    def at(nm, ty): q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs[0].default_value = nm; return q.outputs[0]
    er = N.new('FunctionNodeEulerToRotation'); L.new(at('rot', 'FLOAT_VECTOR'), er.inputs[0])
    for a, b in ((gi.outputs[0], ip.inputs['Points']), (ci.outputs[0], ip.inputs['Instance']), (at('idx', 'INT'), ip.inputs['Instance Index']), (er.outputs[0], ip.inputs['Rotation']), (at('siz', 'FLOAT_VECTOR'), ip.inputs['Scale']), (ip.outputs[0], go.inputs[0])): L.new(a, b)
    o.modifiers.new('GN', 'NODES').node_group = g; return o

def glow(name, col, e, rand=0, off=0, cool=.32, base=(.3, .3, .3)):
    """glowing material for lamps and windows. On scattered copies each one differs: rand = brightness spread, off = share that is dark, cool = share with cold light"""
    m = mat(name, base, .6); T = m.node_tree; b = bsdf(m); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = e
    if rand or off:
        def math_(op, *a):
            q = T.nodes.new('ShaderNodeMath'); q.operation = op
            for i, v in enumerate(a): T.links.new(v, q.inputs[i]) if hasattr(v, 'links') else setattr(q.inputs[i], 'default_value', v)
            return q.outputs[0]
        r = T.nodes.new('ShaderNodeObjectInfo').outputs['Random']; v = math_('MULTIPLY', math_('MULTIPLY_ADD', math_('FRACT', math_('MULTIPLY', r, 7.31)), rand, 1-rand/2), e)
        T.links.new(math_('MULTIPLY', v, math_('GREATER_THAN', r, off)), b.inputs['Emission Strength'])
        x = T.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; T.links.new(math_('GREATER_THAN', math_('FRACT', math_('MULTIPLY', r, 23.7)), 1-cool), x.inputs[0]); x.inputs[6].default_value = (*col, 1); x.inputs[7].default_value = (.62, .80, 1, 1); T.links.new(x.outputs[2], b.inputs['Emission Color'])
    return m
