# Car accessory reel (16 s): a small printed clip that keeps a dashboard button pressed. Units: 1 Blender unit = 1 cm. x right, y into the dash, z up.
import bpy, math, random, os, sys
from mathutils import Vector, Matrix
random.seed(4)
HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
FPS = 30
OFF = 36       # the aerial opening adds 1.2 s
S1 = 1; S2, S3, S4, S5, S6, S7, END = (q+OFF for q in (61, 113, 186, 263, 291, 326, 390))

def interp(kind):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = kind
interp('BEZIER')

# ---------- helpers ----------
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
    if os.path.exists('C:/Windows/Fonts/'+font): c.font = bpy.data.fonts.load('C:/Windows/Fonts/'+font, check_existing=True)     # else Blender's built-in font
    c.materials.append(mat)
    o = link(bpy.data.objects.new(name, c), parent); o.location = loc; o.rotation_euler = rot
    return o

def disc(name, r, y0, y1, mat, loc, parent=None, bevel=0.05):
    return loft(name, [(2*r, 2*r, r, y1), (2*r, 2*r, r, y0+bevel), (2*r-2*bevel, 2*r-2*bevel, r, y0)], mat, True, True, loc, parent=parent)

def key(o, path, val, fr, idx=-1):
    if '.' in path or '[' in path: raise ValueError
    if idx >= 0: getattr(o, path)[idx] = val
    else: setattr(o, path, val)
    o.keyframe_insert(path, frame=fr, index=idx)

# ---------- materials ----------
XRAY = []   # value nodes that turn a material to glass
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
    s = bsdf(m).inputs['Emission Strength']; s.default_value = val; s.keyframe_insert('default_value', frame=fr)

cream   = mat('CreamPlastic', (0.70, 0.62, 0.51), 0.52, bump=('leather', 15, 0.4, 0.025), xray=True, vary=0.07)
butt    = mat('ButtonPlastic', (0.66, 0.60, 0.50), 0.42, bump=('noise', 40, 0.05, 0.01), xray=True, vary=0.05)
beige   = mat('BeigeLower', (0.55, 0.44, 0.32), 0.6, bump=('leather', 9, 0.2, 0.03))
tan     = mat('TanLeather', (0.43, 0.145, 0.05), 0.46, bump=('leather', 7, 0.3, 0.035), vary=0.08)
thread  = mat('Thread', (0.30, 0.095, 0.035), 0.8)
dark    = mat('DarkGap', (0.008, 0.008, 0.009), 0.6, xray=True)
blk     = mat('BlackPlastic', (0.018, 0.018, 0.02), 0.5, bump=('leather', 9, 0.2, 0.03), vary=0.08)
blkl    = mat('BlackLeather', (0.022, 0.022, 0.025), 0.42, bump=('leather', 7, 0.3, 0.035))
piano   = mat('PianoBlack', (0.006, 0.006, 0.007), 0.08, coat=1)
gun     = mat('Gunmetal', (0.09, 0.09, 0.095), 0.3, metal=1)
chrome  = mat('Chrome', (0.75, 0.75, 0.76), 0.14, metal=1)
dashtop = mat('DashTop', (0.055, 0.075, 0.09), 0.65, bump=('leather', 6, 0.3, 0.04))
def lampbase(m, c=(.02,.02,.02)): bsdf(m).inputs['Base Color'].default_value=(*c,1)
ink     = mat('IconInk', (0.05, 0.05, 0.07), 0.5)
clipm   = mat('ClipMatteBlack', (0.022, 0.022, 0.025), 0.5, bump=('layers', 13, 0.22, 0.012), spec=0.45)
ledm    = mat('ISG_LED', (1.0, 0.22, 0.005), 0.4, emit=0.001)
led2    = mat('LED_off', (0.05, 0.05, 0.045), 0.4)
steel   = mat('SpringSteel', (0.8, 0.8, 0.82), 0.2, metal=1)
pcb     = mat('PCB', (0.01, 0.10, 0.07), 0.4, coat=0.5)
gold    = mat('Contact', (0.95, 0.60, 0.18), 0.25, metal=1)
cyan    = mat('CyanGlow', (0.05, 0.6, 1.0), 0.4, emit=2.2)
white   = mat('UIWhite', (0.9, 0.95, 1.0), 0.4, emit=2.2)
uiblue  = mat('UIBlue', (0.1, 0.45, 1.0), 0.4, emit=1.6)
uired   = mat('UIRed', (1.0, 0.05, 0.03), 0.4, emit=3)
uiamber = mat('UIAmber', (1.0, 0.36, 0.02), 0.4, emit=0)
uigreen = mat('UIGreen', (0.05, 1.0, 0.25), 0.4, emit=0)
for _m in (uiamber,uigreen,uired,uiblue,white,cyan): lampbase(_m)
mat_floor = mat('Mat', (0.02, 0.022, 0.026), 0.6, bump=('noise', 3, 0.4, 0.1))
line    = mat('QuiltLine', (0.16, 0.16, 0.17), 0.7)

# ---------- switch panel ----------
BW, BH, GAP = 2.14, 2.28, 0.075
COLX = [-3.30, -1.10, 1.10, 3.30]
PW, PH = 8.95, 4.85
def button(name, cx, cz, radii, parent=None):
    r = radii
    def g(i, y): return (BW-2*i, BH-2*i, tuple(max(q-i, 0.02) for q in r), y)
    return loft(name, [g(0.0, 1.1), g(0.0, 0.10), g(0.02, 0.045), g(0.055, 0.012), g(0.11, 0.0)], butt, True, True, (cx, 0, cz), parent=parent)
btn = {}
for c, x in enumerate(COLX):
    for row, z in enumerate((1.19, -1.19)):
        R = [0.06]*4
        if c == 0 and row == 0: R[1] = 0.5
        if c == 0 and row == 1: R[2] = 0.5
        if c == 3 and row == 0: R[0] = 0.5
        if c == 3 and row == 1: R[3] = 0.5
        btn[(c, row)] = button(f'Button_{c}{row}', x, z, R)
isg = btn[(0, 1)]; isg.name = 'Button_ISG_OFF'
loft('PanelWell', [(PW, PH, .6, 0.35), (PW, PH, .6, 1.2)], dark, False, True)
bar = loft('DividerBar', [(8.0, .17, .08, .3), (8.0, .17, .08, -.05), (7.94, .11, .05, -.09)], gun, True, True, (0.42, 0, 0))

# moulded surround (pod)
loft('SwitchPod', [
    (PW, PH, .60, 1.2), (PW, PH, .60, .06), (PW+.05, PH+.05, .62, 0.0), (PW+.16, PH+.16, .68, -.03),
    (PW+.9, PH+.9, 1.0, -.10, .1, 0), (PW+1.5, PH+1.5, 1.3, -.16, .2, 0), (PW+2.0, PH+2.0, 1.5, -.10, .3, 0), (PW+2.6, PH+2.4, 1.7, .10, .5, -.05),
    (PW+8.4, PH+3.6, 2.2, .30, 2.6, -.2), (PW+9.6, PH+4.6, 2.6, .55, 2.6, -.3), (PW+10.6, PH+5.4, 3.0, 1.3, 2.6, -.4),
    (PW+11.2, PH+6.0, 3.2, 2.8, 2.6, -.5), (PW+11.4, PH+6.2, 3.2, 9, 2.6, -.5)], cream, False, False, smooth=60)
# dimmer module
loft('DimmerGap', [(2.7, 4.5, .6, .8), (2.7, 4.5, .6, .235)], dark, False, True, (7.6, 0, 0))
loft('DimmerFace', [(2.56, 4.36, .55, .6), (2.56, 4.36, .55, .2), (2.42, 4.22, .5, .13)], butt, True, True, (7.6, 0, 0))
cyl = disc('DimmerRoller', 1.0, -.35, .35, butt, (7.6, .55, .1)); cyl.rotation_euler = (0, 0, math.pi/2)
for i in range(24):
    a = i/24*math.tau
    box(f'rib{i}', (.6, .05, .06), (7.6, .55+1.01*math.cos(a), .1+1.01*math.sin(a)), butt, rot=(a, 0, 0))

# icons (parented so they move with their button)
def icon_isg(p):
    y = -.004
    text('ISG_A', 'A', .44, (0, y, .43), ink, p, 'arialbd.ttf')
    a0, a1 = math.radians(-60), math.radians(222)
    pts = [(.30*math.cos(a0+(a1-a0)*i/40), y, .43+.30*math.sin(a0+(a1-a0)*i/40)) for i in range(41)]
    tube('ISG_arc', pts, .017, ink, parent=p)
    e = Vector((.30*math.cos(a0), y, .43+.30*math.sin(a0)))
    mesh('ISG_arrow', [tuple(e+Vector(q)) for q in ((-.13, 0, -.02), (.05, 0, -.10), (.06, 0, .10))], [(0, 1, 2)], ink, 0, p)
    text('ISG_OFF', 'OFF', .36, (0, y, -.06), ink, p)
def led_slot(p, m, z=-.42):
    loft('LEDslot', [(.40, .15, .07, .02), (.40, .15, .07, -.006)], m, True, True, (0, 0, z), parent=p)
    for i in range(6): box('LEDrib', (.012, .008, .15), (-.15+.06*i, -.007, z), dark, parent=p)
def car_icon(p, dz=0.2, s=1.0):
    y = -.004
    P = [(-.38, -.10), (-.38, .04), (-.24, .09), (-.12, .22), (.12, .22), (.26, .09), (.38, .05), (.38, -.10)]
    tube('car', [(a*s, y, b*s+dz) for a, b in P], .015, ink, True, p)
    for x in (-.2, .2): tube('whl', [(x*s+.075*math.cos(t/12*math.tau), y-.002, dz-.10*s+.075*math.sin(t/12*math.tau)) for t in range(12)], .017, ink, True, p)
icon_isg(isg); led_slot(isg, ledm)
hd = btn[(1, 1)]; car_icon(hd, .28); led_slot(hd, led2)
tube('slope', [(-.4, -.004, -.02), (.05, -.004, -.02), (.05, -.004, -.1), (.42, -.004, -.1)], .013, ink, parent=hd)
es = btn[(1, 0)]
tube('esc', [(-.2, -.004, .16), (-.2, -.004, .33), (-.13, -.004, .5), (.13, -.004, .5), (.2, -.004, .33), (.2, -.004, .16)], .017, ink, True, es)
for x in (-.14, .14): tube('skid', [(x+.05*math.sin(i*.9), -.004, .1-.03*i) for i in range(8)], .013, ink, parent=es)
text('ESC_OFF', 'OFF', .34, (0, -.004, -.3), ink, es)

# internals only seen in the glass shot (illustrative)
inner = []
cx, cz = COLX[0], -1.19
turns, npt = 7, 24
sp = tube('Spring', [(.42*math.cos(i/npt*math.tau), i/(turns*npt)*1.5, .42*math.sin(i/npt*math.tau)) for i in range(turns*npt+1)], .05, steel, loc=(cx, 1.15, cz+.1))
inner += [sp, disc('Plunger', .2, 0, 1.3, steel, (cx, 1.1, cz+.1)), box('PCB', (8.6, .12, 4.4), (0, 2.75, 0), pcb, .03),
          disc('Contact', .3, 0, .1, gold, (cx, 2.6, cz+.1))]
for x in COLX[1:]:
    inner.append(disc('Contact', .3, 0, .1, gold, (x, 2.6, cz+.1)))
for i in range(16):
    inner.append(box('smd', (random.uniform(.15, .5), .15, random.uniform(.12, .35)), (random.uniform(-4, 4), 2.62, random.choice((1, -1))*random.uniform(.1, 2.0)), piano if i % 2 else gold, .02))
for o in inner:
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=S4)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=S5)

# ---------- THE CLIP (shape read from close-up frames of the shop's own video) ----------
clip = link(bpy.data.objects.new('ISG_Clip', None)); clip.empty_display_size = 1
CW, EAR_W, EAR_H, STRIP, T = 2.04, .60, .50, .17, .21
z0 = -.13
prof = [(-CW/2, z0), (CW/2, z0), (CW/2, z0+EAR_H), (CW/2-EAR_W, z0+EAR_H), (CW/2-EAR_W, z0+STRIP), (-CW/2+EAR_W, z0+STRIP), (-CW/2+EAR_W, z0+EAR_H), (-CW/2, z0+EAR_H)]
n = len(prof)
v = [(x, 0, z) for x, z in prof] + [(x, T, z) for x, z in prof]
f = [tuple(range(n)), tuple(range(2*n-1, n-1, -1))] + [(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)]
face = mesh('Clip_Face', v, f, clipm, 30, clip)
b = face.modifiers.new('b', 'BEVEL'); b.width = .022; b.segments = 3; b.limit_method = 'ANGLE'
bl = [(-CW/2+.02, T-.03), (CW/2-.02, T-.03), (CW/2-.16, 1.55), (-CW/2+.16, 1.55)]
bt = .075
v = [(x, y, z0+.02) for x, y in bl] + [(x, y, z0+.02+bt) for x, y in bl]
blade = mesh('Clip_Blade', v, [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], clipm, 30, clip)
b = blade.modifiers.new('b', 'BEVEL'); b.width = .015; b.segments = 2
# scan band inside clip material
N, L = clipm.node_tree.nodes, clipm.node_tree.links
geo = N.new('ShaderNodeNewGeometry'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sx.inputs[0])
scan = N.new('ShaderNodeValue'); scan.name = 'SCAN'
sb = N.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; L.new(sx.outputs['Z'], sb.inputs[0]); L.new(scan.outputs[0], sb.inputs[1])
ab = N.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; L.new(sb.outputs[0], ab.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = .07; mr.inputs['To Min'].default_value = 9; mr.inputs['To Max'].default_value = 0
L.new(ab.outputs[0], mr.inputs['Value']); L.new(mr.outputs[0], bsdf(clipm).inputs['Emission Strength'])
bsdf(clipm).inputs['Emission Color'].default_value = (.05, .6, 1, 1)

# ---------- cabin ----------
exec(compile(open(os.path.join(HERE, 'interior.py'), encoding='utf8').read(), 'interior.py', 'exec'))

# ---------- street ----------
import bmesh
exec(compile(open(os.path.join(HERE, 'street.py'), encoding='utf8').read(), 'street.py', 'exec'))

# ---------- hologram ----------
holo = link(bpy.data.objects.new('Holo', None)); holo.location = (COLX[0], -4.4, -2.0); holo.rotation_euler = (math.pi/2, 0, 0)  # flat, just above the mirror
HC = Vector((COLX[0], -4.4, -.95))
def ring(r, a0, a1, th, nm):
    e = link(bpy.data.objects.new(nm, None), holo)
    tube(nm+'T', [(r*math.cos(math.radians(a0+(a1-a0)*i/60)), 0, r*math.sin(math.radians(a0+(a1-a0)*i/60))) for i in range(61)], th, cyan, parent=e); return e
r1, r2, r3 = ring(1.85, 0, 250, .011, 'HR1'), ring(2.02, 90, 180, .025, 'HR2'), ring(1.70, 200, 300, .008, 'HR3')
r3b = ring(1.70, 20, 120, .008, 'HR4')
ticks = link(bpy.data.objects.new('HTicks', None), holo)
for i in range(60):
    a = i/60*math.tau; tube('ht', [(1.92*math.cos(a), 0, 1.92*math.sin(a)), ((1.95+.05*(i % 5 == 0))*math.cos(a), 0, (1.95+.05*(i % 5 == 0))*math.sin(a))], .006, cyan, parent=ticks)
for o in [holo]+[x for x in holo.children_recursive]:
    if o.type == 'EMPTY': continue
    for fr, h in ((1, True), (S3+6, False), (S4, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
holo.scale = (.01,)*3; holo.keyframe_insert('scale', frame=S3+6); holo.scale = (1,)*3; holo.keyframe_insert('scale', frame=S3+20)
interp('LINEAR')
for o, a in ((r1, 200), (r2, -260), (r3, 120), (r3b, 120), (ticks, -40)):
    key(o, 'rotation_euler', 0, S3, 1); key(o, 'rotation_euler', math.radians(a), S4, 1)
interp('BEZIER')
# mirror floor under the floating clip (true reflection in Cycles, planar probe for the EEVEE viewport)
MZ = -2.05
mir = bpy.data.materials.new('MirrorFloor'); mir.use_nodes = True
N, L = mir.node_tree.nodes, mir.node_tree.links; N.clear()
mo = N.new('ShaderNodeOutputMaterial'); mx = N.new('ShaderNodeMixShader'); tr = N.new('ShaderNodeBsdfTransparent'); gl = N.new('ShaderNodeBsdfGlossy')
gl.inputs['Color'].default_value = (.50, .60, .68, 1); gl.inputs['Roughness'].default_value = .045
L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], mo.inputs[0])
for fr, k in ((1, 0), (S3+5, 0), (S3+20, 1), (S4, 1)):
    mx.inputs[0].default_value = k; mx.inputs[0].keyframe_insert('default_value', frame=fr)
floor = mesh('MirrorFloor', [(-30, -11.5, MZ), (25, -11.5, MZ), (25, -.4, MZ), (-30, -.4, MZ)], [(0, 1, 2, 3)], mir, 0)
probe = link(bpy.data.objects.new('PlanarReflection', bpy.data.lightprobes.new('PlanarReflection', 'PLANE'))); probe.location = (COLX[0], -5.5, MZ+.01); probe.scale = (6, 5, 1)
for o in (floor, probe):
    for fr, h in ((1, True), (S3+5, False), (S4, True)): o.hide_render = h; o.keyframe_insert('hide_render', frame=fr); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=fr)
# click shockwave
shock = tube('ClickPulse', [(math.cos(i/64*math.tau), 0, math.sin(i/64*math.tau)) for i in range(64)], .006, cyan, True, loc=(COLX[0], -.25, -1.6))
CLICK = 230+OFF
for fr, h in ((1, True), (CLICK, False), (CLICK+16, True)): shock.hide_render = h; shock.keyframe_insert('hide_render', frame=fr)
shock.scale = (.3,)*3; shock.keyframe_insert('scale', frame=CLICK); shock.scale = (3.2,)*3; shock.keyframe_insert('scale', frame=CLICK+16)

# ---------- lights ----------
def light(nm, kind, loc, target, energy, col, size=10, sy=None):
    d = bpy.data.lights.new(nm, kind); d.energy = energy; d.color = col
    if kind == 'AREA': d.shape = 'RECTANGLE'; d.size = size; d.size_y = sy or size
    o = link(bpy.data.objects.new(nm, d)); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
sun = light('Sun', 'SUN', (-60, -80, 120), (0, 0, 0), 2.6, (1, .90, .76)); sun.data.angle = math.radians(2.5)
door = light('DoorLight', 'AREA', (-35, -75, 45), (0, 0, 0), 26000, (1, .97, .92), 55, 40)
c1 = light('CyanKey', 'AREA', (-14, -9, 7), (COLX[0], -3, -1), 0, (.12, .55, 1), 8, 5)
c2 = light('CyanRim', 'AREA', (6, -1.6, 3.4), (COLX[0], -4.4, -1), 0, (.35, .75, 1), 5, 2)
c3 = light('SoftKey', 'AREA', (-7, -7, 5), (COLX[0], -4.4, -1), 0, (.80, .90, 1), 6, 3)
light('StartFill', 'AREA', (SX-9, -24, SZ+14), (SX, -6, SZ), 2200, (1,.96,.9), 14, 8)
pf = light('PanelFill', 'AREA', (-16, -20, 14), (-3, 0, -1), 0, (1, .96, .9), 12, 8)
for fr, e in ((1, 2600), (S2, 2600), (S2+30, 3600), (S3, 3600), (S3+14,0),(S4-1,0),(S4,420),(S5-8,420),(S5-1,6000),(S5,0),(S6-1,0), (S6, 6500), (S7-1, 6500), (S7, 2600)): key(pf.data, 'energy', e, fr)
c4 = light('ClipUnder', 'AREA', (-9, -9, -7), (COLX[0], -1, -2), 0, (.75, .9, 1), 5, 3)
lk = bpy.data.collections.new('ClipOnlyLight')
for o in (face, blade, sp): lk.objects.link(o)
for o in (c2, c3, c4): o.light_linking.receiver_collection = lk
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
N, L = w.node_tree.nodes, w.node_tree.links; bg = next(n for n in N if n.type == 'BACKGROUND')
tc = N.new('ShaderNodeTexCoord'); sp_ = N.new('ShaderNodeSeparateXYZ'); cr = N.new('ShaderNodeValToRGB')
L.new(tc.outputs['Generated'], sp_.inputs[0]); L.new(sp_.outputs['Z'], cr.inputs[0]); L.new(cr.outputs[0], bg.inputs[0])
cr.color_ramp.elements[0].color = (.80, .80, .76, 1); cr.color_ramp.elements[1].color = (.20, .40, .75, 1); cr.color_ramp.elements[1].position = .6
bg2 = N.new('ShaderNodeBackground'); bg2.inputs[1].default_value = 1.75; L.new(cr.outputs[0], bg2.inputs[0])   # brighter sky, seen by the camera only
lp_ = N.new('ShaderNodeLightPath'); mxw = N.new('ShaderNodeMixShader'); wo = next(n for n in N if n.type == 'OUTPUT_WORLD')
L.new(lp_.outputs['Is Camera Ray'], mxw.inputs[0]); L.new(bg.outputs[0], mxw.inputs[1]); L.new(bg2.outputs[0], mxw.inputs[2]); L.new(mxw.outputs[0], wo.inputs[0])
SKYCAM, SUNE, AIRD, INSUN, DOORE = .27, 11.0, 6e-7, 1.3, 19000; MIST, BEAME, BEAMT = 4.2e-5, 10.0, .25     # look controls
def daylight(k, fr):
    bg.inputs[1].default_value = 1.0*k; bg.inputs[1].keyframe_insert('default_value', frame=fr)
    key(sun.data, 'energy', INSUN*k, fr); key(door.data, 'energy', DOORE*k, fr)
def holo_l(k, fr):
    key(c1.data, 'energy', 230*k, fr); key(c2.data, 'energy', 900*k, fr); key(c3.data, 'energy', 1500*k, fr); key(c4.data, 'energy', 1100*k, fr)
for fr, k in ((1, 1), (S3-2, 1), (S3+14, .07), (S5-8, .07), (S5-1, .9), (S5, 1), (END, 1)): daylight(k, fr); holo_l(0 if k > .5 else 1, fr)

for fr, a_, b_ in ((S3+14, 2300, 1900), (S4-1, 2300, 1900), (S4, 1500, 900)): key(c3.data, 'energy', a_, fr); key(c2.data, 'energy', b_, fr)
front = light('ClipFront', 'AREA', (-1, -13, 4), HC, 0, (.85, .93, 1), 4, 4); front.light_linking.receiver_collection = lk
for fr, e in ((1, 0), (S3+4, 0), (S3+14, 380), (S4-1, 380), (S4, 0)): key(front.data, 'energy', e, fr)
# ---------- animation ----------
# rpm needle: idle -> dead at 20 -> alive in the last shot
def rpm(k, fr): key(needle, 'rotation_euler', -math.radians(225-270*k), fr, 1)
for fr, k in ((1, .13), (8, .14), (16, .13), (30, 0), (S7-1, 0), (S7, .13), (S7+14, .15), (S7+40, .38), (END, .34)): rpm(k, fr)
for fr, e in ((1, 0), (24, 0), (27, 2.6), (S7-1, 2.6), (S7, 0)): key_emit(uiamber, e, fr)
for fr, e in ((1, 0), (S7-1, 0), (S7, 2)): key_emit(uigreen, e, fr)
for o, seq in ((t1, ((1, True), (24, False), (S7, True))), (t2, ((1, True), (S7, False)))):
    for fr, h in seq: o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
for fr, r_, g_ in ((1, 1.3, 0), (S7-1, 1.3, 0), (S7+5, 1.3, 0), (S7+6, 0, .9), (END, 0, .9)): key_emit(tred, r_, fr); key_emit(tgrn, g_, fr)
for fr, e in ((1, 1.7), (S7+7, 1.7), (S7+10, .25)): key_emit(tail, e, fr)
key(car, 'location', 640, 1, 1); key(car, 'location', 640, S7+6, 1); key(car, 'location', 1900, END, 1)
key(street, 'location', 0, S7+16, 1); key(street, 'location', -420, END, 1)
# glass
for m, v_ in XRAY:
    for fr, k in ((1, 0), (S4+4, 0), (S4+18, 1), (S5-12, 1), (S5-2, 0)):
        v_.outputs[0].default_value = k; v_.outputs[0].keyframe_insert('default_value', frame=fr)
# button press, clip travel
PRESS = .17
for fr, y in ((1, 0), (CLICK-14, 0), (CLICK-2, PRESS+.08), (CLICK+3, PRESS)): key(isg, 'location', y, fr, 1)
for fr, s in ((1, 1), (CLICK-14, 1), (CLICK-2, .80), (CLICK+3, .86)): key(sp, 'scale', s, fr, 1)
SEAT = Vector((COLX[0], -.07, -1.19-BH/2+.015))
for fr, h in ((1, True), (S3, False)):
    for o in (face, blade): o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
def clipkey(fr, loc, rot, s=1):
    clip.location = loc; clip.rotation_euler = [math.radians(a) for a in rot]; clip.scale = (s,)*3
    for p in ('location', 'rotation_euler', 'scale'): clip.keyframe_insert(p, frame=fr)
clipkey(S3, HC+Vector((2.5, -3, 2.5)), (60, 20, -200))
clipkey(S3+20, HC, (28, 0, -35)); clipkey(S3+52, HC, (34, 0, 145)); clipkey(S4-1, HC, (22, 0, 335))
interp('CONSTANT'); clipkey(S4-1, HC, (22, 0, 335)); interp('BEZIER')
clipkey(S4, SEAT+Vector((0, -4.2, 0)), (0, 0, 0)); clipkey(S4+16, SEAT+Vector((0, -3.6, 0)), (0, 0, 0))
clipkey(CLICK, SEAT, (0, 0, 0)); clipkey(END, SEAT, (0, 0, 0))
interp('LINEAR')
for fr, z in ((1, 50), (S3+22, -.1), (S3+40, -2.0), (S3+41, -2.0), (S3+62, -.1), (S3+63, 50), (S4, 50)):
    scan.outputs[0].default_value = z; scan.outputs[0].keyframe_insert('default_value', frame=fr)
interp('BEZIER')
# LED + engine start
for fr, e in ((1, 0), (S6+8, 0), (S6+12, 3), (S6+16, 1.7), (END, 1.7)): key_emit(ledm, e, fr)
bsdf(ledm).inputs['Base Color'].default_value = (.10, .07, .05, 1)
for fr, y in ((1, 0), (S5+6, 0), (S5+10, .3), (S5+16, 0)): key(start, 'location', y, fr, 1)
interp('CONSTANT')
s_ = bsdf(sled).inputs['Emission Color']
for fr, c in ((1, (1, .05, .02, 1)), (S5+11, (1, .05, .02, 1)), (S5+12, (.01, 1, .08, 1))): s_.default_value = c; s_.keyframe_insert('default_value', frame=fr)
interp('BEZIER')

# ---------- cameras ----------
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
        o.keyframe_insert('location', frame=fr); o.keyframe_insert('rotation_quaternion', frame=fr); d.dof.keyframe_insert('focus_distance', frame=fr); d.keyframe_insert('lens', frame=fr)
    mk = sc.timeline_markers.new(nm, frame=start_f); mk.camera = o; return o
OFFB = Vector((COLX[0], 0, -1.2))
eye, look = (-27, -88, 42.5), (-31, 0, 18.5)
e2, l2 = (-26, -84, 42), (-29.5, 0, 17.5)
CUT0 = 62      # outside -> inside
c = cam('Cam1_RedLight', CUT0, 22, 1.5, [(CUT0, eye, look, 78), (S2, e2, l2, 75)])
cam('Cam2_Dive', S2, 22, 2.0, [(S2, e2, l2, 75, 22), (S2+18, (6, -52, 28), (-4, 0, 9), 54, 28), (S2+31, (7.5, -30, 13), (-2, 0, 2), 33, 34), (S2+43, (-1.6, -15, 3.2), OFFB, 15.5, 42), (S3, (-2.2, -13, 2.2), OFFB, 13.3, 45)])
cam('Cam3_Scan', S3, 45, 5.6, [(S3, (-2.2, -13, 2.2), OFFB, 13.3), (S3+20, (-3.0, -13, 1.4), HC, 8.9), (S4, (-3.6, -11.9, .7), HC, 7.7)])
cam('Cam4_Glass', S4, 45, 8, [(S4, (-9.2, -8.6, -4.6), (-3.2, -1.4, -1.7), 9.7), (CLICK, (-9.6, -5.6, -4.4), (-3.2, .5, -1.7), 9.2), (S5-1, (-6.6, -9.4, -1.6), (-3.2, .2, -1.4), 10.2)])
cam('Cam5_Start', S5, 50, 4, [(S5, (SX-4.5, -24, SZ+5), (SX, -6, SZ)), (S6-1, (SX-2.5, -20.5, SZ+3), (SX, -6, SZ))])
cam('Cam6_Proof', S6, 60, 5.6, [(S6, (-1.0, -14.5, 2.6), (-3.0, 0, -1.0)), (S7-1, (-2.4, -11.0, .9), (-3.15, 0, -1.25))])
cam('Cam7_GreenLight', S7, 22, 1.5, [(S7, e2, l2, 75), (END, eye, look, 78)])
exec(compile(open(os.path.join(HERE, 'aerial.py'), encoding='utf8').read(), 'aerial.py', 'exec'))
sc.camera = c0

exec(compile(open(os.path.join(HERE, 'air.py'), encoding='utf8').read(), 'air.py', 'exec'))

# ---------- render ----------
sc.frame_start, sc.frame_end = 1, END; sc.render.fps = FPS
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = 1080, 1920
cy = sc.cycles; cy.device = 'GPU'; cy.samples = 64; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04
cy.use_denoising = True; cy.denoiser = 'OPTIX'; cy.max_bounces = 6; cy.transparent_max_bounces = 24; cy.sample_clamp_indirect = 4
cy.caustics_reflective = cy.caustics_refractive = False
r.use_motion_blur = True; r.motion_blur_shutter = .5; r.use_persistent_data = True
r.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('look', e)
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'BEZIER'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'scene.blend'))
print('BUILD OK', len(bpy.data.objects))
