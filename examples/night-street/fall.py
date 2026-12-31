from kit import *
import numpy as np, random, math, os, bmesh, bpy
from mathutils import Matrix, Vector, Quaternion
END = 450; setup(END); sc = bpy.context.scene
exec(open(os.path.join(HERE, 'key.py'), encoding='utf8').read())
exec(open(os.path.join(HERE, 'city.py'), encoding='utf8').read())
def curve(*K):
    """smooth curve through (frame, value) keys that never overshoots"""
    x = np.array([k[0] for k in K], float); y = np.array([np.atleast_1d(k[1]) for k in K], float); d = np.diff(y, axis=0)/np.diff(x)[:, None]; m = np.zeros_like(y); m[0] = d[0]*0; m[-1] = d[-1]
    for i in range(1, len(x)-1): a, b = d[i-1], d[i]; m[i] = np.where(a*b > 0, 2*a*b/np.where(np.abs(a+b) > 1e-9, a+b, 1), 0)
    def f(t):
        if t <= x[0]: return y[0].copy()
        if t >= x[-1]: return y[-1].copy()
        i = int(np.searchsorted(x, t)-1); h = x[i+1]-x[i]; u = (t-x[i])/h; return (2*u**3-3*u**2+1)*y[i]+(u**3-2*u**2+u)*h*m[i]+(-2*u**3+3*u**2)*y[i+1]+(u**3-u**2)*h*m[i+1]
    return f
interp('LINEAR'); CUT1, CUT2 = 226, 376; LZ = 3.52
rig = empty('Rig'); tum = empty('Tumble', rig); nk = make_key(tum); P = make_case(rig); strap = P['strap']
px = curve((1, -936), (9, -935.5), (30, -915), (42, -893), (60, -866), (150, -700), (225, -640)); pz = curve((1, PZ+.63), (41, PZ+.63), (47, PZ-1.5), (53, PZ-14), (60, PZ-52), (75, 8890), (100, 8060), (125, 7080), (150, 6260), (160, 6060), (170, 5990), (213, 5770), (219, 5670), (225, 5180))
gz = curve((226, 190), (230.6, LZ-.5), (233, LZ+.55), (236, LZ-.1), (239, LZ)); ry = curve((1, 0), (164, 0), (178, -16), (200, 8), (225, 26))
gy = curve((226, 26), (232, 16), (240, 14), (330, 14)); fy = curve((376, 24), (392, 40), (450, 214))
pit = curve((1, -90), (39, -90), (47, -120), (55, -168), (75, -262), (100, -400), (130, -560), (158, -702), (168, -720)); ya = curve((1, -70), (38, -72), (60, -58), (100, -20), (150, -4), (168, 0)); ro = curve((1, 0), (44, 0), (100, 150), (150, 330), (166, 360))
def key_pos(f):
    if f < CUT1: return Vector((px(f)[0], .6*math.sin(f*.05), pz(f)[0]))
    return Vector((IMP.x, 0, gz(f)[0]))
for f in range(1, END+1):
    rig.location = key_pos(f); rig.rotation_euler = (0, 0, math.radians((ry if f < CUT1 else gy if f < CUT2 else fy)(f)[0])); insert(rig, 'location', f); insert(rig, 'rotation_euler', f)
    if f <= 170: tum.rotation_mode = 'QUATERNION'; q = Matrix.Rotation(math.radians(ya(f)[0]), 3, 'Z') @ Matrix.Rotation(math.radians(pit(f)[0]), 3, 'X') @ Matrix.Rotation(math.radians(ro(f)[0]), 3, 'Z'); q = q.to_quaternion(); q0 = globals().get('q_prev', q); q = -q if q0.dot(q) < 0 else q; q_prev = q; tum.rotation_quaternion = q; insert(tum, 'rotation_quaternion', f)

# ----- the armour: every piece chases the key, circles it, then docks along its own axis -----
def part(o, home, T, axis, phi, h, spin, r=6.2, pre=8, turns=0, start=96):
    home = Vector(home); axis = Vector(axis); rr_ = random.Random(phi); t0 = T-15
    for f in range(start, END+1):
        if f > T+1: break
        a = phi+(f-start)*.028; k = sm(start, start+30, f); orb = Vector((math.cos(a)*r, math.sin(a)*r*.55+2.2, h*.6+(1-k)*(42+10*math.sin(phi*3)))); rot = Vector([spin[i]*(T-7-f)*.055 for i in range(3)]) if f < T-7 else Vector((0, 0, 0))
        prep = home+axis*pre
        if f <= t0: p = orb
        elif f <= T-6: u = sm(t0, T-6, f); p = orb.lerp(prep, u)
        else: u = min(1, (f-(T-6))/6); p = prep.lerp(home, u**2.2)
        o.location = p; insert(o, 'location', f)
        if turns: rot = Vector((rot.x*.4, 0, 0)); e = Matrix.Rotation(math.radians(-360*turns*max(0, T-f)/6), 3, 'Y') if f > T-7 else Matrix.Rotation(math.radians(-360*turns*7/6), 3, 'Y'); rot = (Matrix.Rotation(rot.x, 3, 'X') @ e).to_euler()
        o.rotation_euler = rot; insert(o, 'rotation_euler', f)
    ms = [q for q in o.children_recursive if q.type != 'EMPTY']+([o] if o.type != 'EMPTY' else []); show(ms, (start, END))
part(P['silF'], (0, 0, 0), 175, (0, -1, 0), 2.2, 2.5, (.9, .5, .3), pre=5); part(P['silB'], (0, 0, 0), 175, (0, 1, 0), 1.2, -1.0, (-.7, .6, .4))
part(P['metalF'], (0, 0, 0), 187, (0, -1, 0), 3.6, 3.4, (.7, -.8, .5), 6.8, pre=5.5); part(P['metalB'], (0, 0, 0), 187, (0, 1, 0), .2, -2.6, (-.8, .7, -.4), 6.8)
for nm, s in (('screwF', -1), ('screwB', 1)):
    for i, o in enumerate(P[nm]): part(o, tuple(o.location), 196+i*1.6 if s < 0 else 196+i*1.6, (0, s, 0), i*1.57+.6*(s > 0), 1.5*math.sin(i*2.3)+s, (1, .6, .3), 7.4, 3.6, 3)
for o in P['screwF']+P['screwB']: pass
part(strap, (0, 0, STRAP_Z), 208, (0, .15, -1), -2.6, -6.5, (.5, .2, .9), 6.0, 5.5)
# strap: whips on, hangs, streams upward in the fast drop, slaps the road, curls out in front
wave = lambda f, A: [A*math.sin(i*.75-f*.55) for i in range(9)]
SP = [(96, [18]*9), (130, wave(3, 22)), (160, wave(9, 24)), (192, wave(14, 26)), (203, [-22, -20, -16, -10, -4, 4, 8, 6, 0]), (208, [16, 18, 18, 14, 8, 2, -4, -6, 0]), (212, [-6, -7, -8, -6, -4, 0, 2, 2, 0]), (217, [2]*9), (225, [16, 18, 20, 18, 14, 8, 4, 0, 0]), (226, [30, 32, 30, 24, 16, 8, 2, 0, 0]), (230, [40, 38, 34, 18, 8, 2, 0, 0, 0]), (231, [34, 26, 18, -6, -6, 0, 0, 0, 0]), (234, [42, 34, 26, 3, 3, 1, 0, 0, 0]), (237, [36, 29, 21, -1, -1, 0, 0, 0, 0]), (241, GROUND)]
for f, a in SP: strap_pose(strap, a, f)
interp('LINEAR'); ub = P['btn'][1]; UP = tuple(ub.location)
for f, d in ((1, 0), (334, 0), (337, .07), (341, .07), (345, 0)): ub.location = (UP[0], UP[1]+d, UP[2]); insert(ub, 'location', f)
prod = [o for o in rig.children_recursive if o.type in ('MESH', 'CURVE', 'FONT')]

# ----- lights that travel with the key -----
def follow(l, off, tgt=(0, 0, 0)):
    for f in range(1, END+1): l.location = key_pos(f)+Vector(off); insert(l, 'location', f)
    l.rotation_euler = (Vector(tgt)-Vector(off)).to_track_quat('-Z', 'Y').to_euler()
def level(l, *K):
    for f, e in K: l.data.energy = e; insert(l.data, 'energy', f)
kl = light('KeyLight', 'AREA', (0, 0, 0), (0, 0, -1), 0, (.80, .90, 1), 22, 30); follow(kl, (-20, -22, 24)); level(kl, (1, 3600), (40, 3600), (60, 3600), (150, 3600), (165, 4200), (225, 4200), (226, 2600), (246, 2600), (256, 0), (338, 0), (352, 500), (372, 1700), (375, 1700), (376, 4200), (450, 5200))
rl = light('RimWarm', 'AREA', (0, 0, 0), (0, 0, -1), 0, (1, .60, .28), 8, 34); follow(rl, (19, 16, 7)); level(rl, (1, 2600), (165, 2600), (225, 2600), (226, 3200), (246, 3200), (255, 0), (352, 0), (372, 2600), (450, 3400))
r2 = light('RimBlue', 'AREA', (0, 0, 0), (0, 0, -1), 0, (.35, .65, 1), 8, 34); follow(r2, (-19, 15, 5)); level(r2, (1, 1500), (246, 1500), (256, 70), (335, 70), (345, 260), (376, 1500), (450, 2200))
fl = light('Flash', 'AREA', (0, 0, 0), (0, 0, -1), 0, (.9, .96, 1), 6, 26); follow(fl, (0, -20, 16)); level(fl, (1, 0), (186, 0), (188, 5200), (195, 0), (207, 0), (209, 8000), (217, 0))
only_light([kl, rl, r2, fl], prod)
sbk = light('SplashBack', 'AREA', (IMP.x+55, 80, 140), (IMP.x, 0, 3), 0, (1, .74, .48), 24, 24); sbl = light('SplashCool', 'AREA', (IMP.x-60, 60, 130), (IMP.x, 0, 3), 0, (.55, .78, 1), 24, 24)
for l, e in ((sbk, 190000), (sbl, 110000)): level(l, (1, 0), (229, 0), (231, e), (244, e), (252, 0))

# ----- power cut, street lamps, car -----
for m, q in POW:
    for f, r in ((1, -1), (244, -1), (247, 350), (251, 2200), (257, 14000), (263, 90000), (351, 90000), (357, 15000), (363, 2600), (368, 400), (371, -1)): q.default_value = r; insert(q, 'default_value', f)
for l in LAMPS:
    d = (Vector(l.location)-IMP).length; fo = 244+3+min(10, d/420); e = l.data.energy
    for f, v in ((1, e), (fo-1, e), (fo, e*.12), (fo+1, e*.6), (fo+2, 0), (351, 0), (round(371-min(9, d/420))-1, 0), (round(371-min(9, d/420)), e)): level(l, (round(f), v))
hl = []
for s in (-1, 1):
    p = hero.matrix_basis @ Vector((s*63, -9, 70)); l = light('HeadBeam', 'SPOT', p, (IMP.x+s*14+4, -130, -10), 0, (1, .94, .84)); l.data.spot_size = 1.15; l.data.spot_blend = .9; l.data.shadow_soft_size = 3.4; hl.append(l)
    al = light('AmberGlow', 'POINT', hero.matrix_basis @ Vector((s*76, 2, 79)), (0, 0, 0), 0, (1, .34, .03)); al.data.shadow_soft_size = 4; hl.append(al)
FL = [(338, 0), (339, 1), (345, 1), (346.0, 0), (351, 0), (352, 1), (358, 1), (359, 0), (390, 0), (391, 1), (402, 1), (403, 0), (418, 0), (419, 1), (430, 1), (431, 0)]
def em(m, K):
    b = bsdf(m)
    for f, v in K: b.inputs['Emission Strength'].default_value = v; insert(b.inputs['Emission Strength'], 'default_value', f)
em(HE['amber'], [(1, 0)]+[(f, v*26) for f, v in FL]+[(450, 0)]); em(HE['drl'], [(1, 0), (338, 0), (340, 7), (450, 7)]); em(HE['tail'], [(1, 0), (338, 0), (340, 6)]); em(HE['head'], [(1, 0), (338, 0), (340, 46), (345, 46), (347, 10), (351, 10), (353, 70), (450, 70)])
for l in hl:
    if l.name.startswith('Amber'): level(l, (1, 0), *[(f, v*2.4e5) for f, v in FL])
    else: level(l, (1, 0), (338, 0), (340, 1.6e6), (345, 1.6e6), (347, 3e5), (351, 3e5), (353, 2.4e6), (450, 2.4e6))
em(icon, [(1, .25), (244, .25), (250, .4), (262, 3.2), (333, 3.2), (337, 5.5), (346, 3.0), (376, 1.4), (450, 1.4)])
if STAGE >= 1:
    for mv, d in TR:
        for f in (1, 225): mv.location = (0, d*f*21, 0); insert(mv, 'location', f)
        mv.location = (0, d*3900 if d > 0 else 2600, 0); insert(mv, 'location', 226); mv.location.y += d*160; insert(mv, 'location', 450)

# ----- rain, splash, rings on the puddles: instanced -----
water = mat('Water', (.95, .98, 1), .02); b = bsdf(water); b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.33; b.inputs['Emission Color'].default_value = (.55, .68, .85, 1); b.inputs['Emission Strength'].default_value = .012
def dropmesh(l_, r):
    return lathe('Drop', [(.001, -r), (r*.7, -r*.7), (r, 0), (r*.8, l_*.3), (r*.35, l_*.75), (.001, l_)], water, None, n_=8)
slow = curve((1, 1), (146, 1), (162, .07), (214, .07), (224, 1)); fallen = np.concatenate([[0], np.cumsum([30*slow(f)[0] for f in range(1, END+1)])])
if STAGE >= 1:
    rainm = mat('RainWater', (.95, .98, 1), .03); b = bsdf(rainm); b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.33; b.inputs['Emission Color'].default_value = (.60, .74, .95, 1); b.inputs['Emission Strength'].default_value = .22; w0, water = water, rainm
    def slabs(nm, objs, x0, x1, y0, y1, dens, need, span, sizes, ref):
        """rain cut into slices along its fall; a slice exists only while the camera can see it"""
        A = min(need(f)[0] for f in range(span[0], span[1]+1)); B_ = max(need(f)[1] for f in range(span[0], span[1]+1)); k = 0; h = 260; objs = [o.data for o in objs]
        while A < B_:
            fs = [f for f in range(span[0], span[1]+1) if need(f)[0] < A+h and need(f)[1] > A]; n = int((x1-x0)*(y1-y0)*h/dens)
            if fs:
                p = np.stack([x0+nr.random(n)*(x1-x0), y0+nr.random(n)*(y1-y0), A+nr.random(n)*h], 1); o = scatter(f'{nm}{k:02d}', [link(bpy.data.objects.new('d', q)) for q in objs], p, np.zeros(n), sizes(n), nr.integers(0, len(objs), n))
                for f in range(max(span[0], fs[0]-1), min(span[1], fs[-1]+1)+1): o.location.z = -ref(f); insert(o, 'location', f)
                show([o], (fs[0], fs[-1]))
            A += h; k += 1
        for q in list(bpy.data.objects):
            if q.data in objs and q.name.startswith('Drop'): bpy.data.objects.remove(q)
    slabs('RainFall', [dropmesh(1.7, .095), dropmesh(.8, .14), dropmesh(2.6, .08)], -895, -520, -110, 330, 6200, lambda f: (key_pos(f).z+fallen[f]-230, key_pos(f).z+fallen[f]+150), (1, 225), lambda n: .6+.9*nr.random(n), lambda f: fallen[f])
    slabs('RainStreet', [dropmesh(2.4, .10), dropmesh(1.4, .13)], IMP.x-230, IMP.x+260, -60, 520, 9500, lambda f: ((f-226)*30, (f-226)*30+330), (226, 450), lambda n: .7+.9*nr.random(n), lambda f: (f-226)*30)
    water = w0
    def timed(o, build):
        g = o.modifiers['GN'].node_group; N, L = g.nodes, g.links; ip = next(q for q in N if q.bl_idname == 'GeometryNodeInstanceOnPoints'); st = N.new('GeometryNodeInputSceneTime'); fr = st.outputs['Frame']
        def m(op, *a): q = N.new('ShaderNodeMath'); q.operation = op; [L.new(v, q.inputs[i]) if hasattr(v, 'is_output') else setattr(q.inputs[i], 'default_value', v) for i, v in enumerate(a)]; return q.outputs[0]
        def at(nm, ty): q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = ty; q.inputs[0].default_value = nm; return q.outputs[0]
        build(N, L, ip, fr, m, at)
    # the ring of water that bursts out of the impact
    n = 8000; a = nr.random(n)*math.tau; sp = 60+330*nr.random(n)**1.6; vz = 60+300*nr.random(n)**1.3; o = scatter('Splash', [dropmesh(.9, .5), dropmesh(1.6, .42)], np.stack([IMP.x+3*np.cos(a), 3*np.sin(a), np.full(n, .2)], 1), nr.random((n, 3))*6, .08+.34*nr.random(n)**2.8, nr.integers(0, 2, n)); at_ = o.data.attributes.new('vel', 'FLOAT_VECTOR', 'POINT'); at_.data.foreach_set('vector', np.stack([sp*np.cos(a), sp*np.sin(a), vz], 1).astype(np.float32).ravel())
    def bs(N, L, ip, fr, m, at):
        t = m('MULTIPLY', m('MAXIMUM', m('SUBTRACT', fr, 230.6), 0), .55/30); sv = N.new('ShaderNodeVectorMath'); sv.operation = 'SCALE'; L.new(at('vel', 'FLOAT_VECTOR'), sv.inputs[0]); L.new(t, sv.inputs['Scale']); cb = N.new('ShaderNodeCombineXYZ'); L.new(m('MULTIPLY', m('MULTIPLY', t, t), -490), cb.inputs[2]); ad = N.new('ShaderNodeVectorMath'); L.new(sv.outputs[0], ad.inputs[0]); L.new(cb.outputs[0], ad.inputs[1])
        sp_ = N.new('GeometryNodeSetPosition'); L.new(ip.inputs['Points'].links[0].from_socket, sp_.inputs['Geometry']); L.new(ad.outputs[0], sp_.inputs['Offset']); L.new(sp_.outputs[0], ip.inputs['Points']); ps = N.new('GeometryNodeInputPosition'); sx = N.new('ShaderNodeSeparateXYZ'); L.new(ps.outputs[0], sx.inputs[0]); k = m('MULTIPLY', m('GREATER_THAN', sx.outputs[2], .02), m('GREATER_THAN', fr, 230.7)); s2 = N.new('ShaderNodeVectorMath'); s2.operation = 'SCALE'; L.new(ip.inputs['Scale'].links[0].from_socket, s2.inputs[0]); L.new(k, s2.inputs['Scale']); L.new(s2.outputs[0], ip.inputs['Scale'])
    timed(o, bs); show([o], (230, 262))
    # rain rings opening and fading on the wet road
    def ring_(r, t): return tube('RingC', [(r*math.cos(a), r*math.sin(a), 0) for a in [i/40*math.tau for i in range(40)]], t, water, True)
    bpy.context.view_layer.update(); rg_ = joined_ = None; me_ = lathe('RingM', [(.93, 0), (.97, .05), (1.0, .07), (1.03, .05), (1.07, 0)], water, None, n_=40); f0 = [p_ for p_ in me_.data.polygons]; bm = bmesh.new(); bm.from_mesh(me_.data); bmesh.ops.delete(bm, geom=[q for q in bm.faces if len(q.verts) > 4], context='FACES'); bm.to_mesh(me_.data); bm.free()
    me_ring = me_.data.name
    n = 2600; p = np.stack([IMP.x+(nr.random(n)-.5)*520, -60+nr.random(n)*420, np.full(n, .02)], 1); d_ = np.hypot(p[:, 0]-IMP.x, p[:, 1]); p = p[d_ > 5]; n = len(p); o = scatter('RainRings', [me_], p, np.zeros(n), (.5+1.5*nr.random(n))); at_ = o.data.attributes.new('ph', 'FLOAT', 'POINT'); at_.data.foreach_set('value', nr.random(n).astype(np.float32))
    def br(N, L, ip, fr, m, at):
        u = m('FRACT', m('ADD', m('MULTIPLY', fr, .045), at('ph', 'FLOAT'))); cb = N.new('ShaderNodeCombineXYZ'); L.new(u, cb.inputs[0]); L.new(u, cb.inputs[1]); L.new(m('MULTIPLY', m('SUBTRACT', 1, u), .5), cb.inputs[2]); v = N.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; L.new(ip.inputs['Scale'].links[0].from_socket, v.inputs[0]); L.new(cb.outputs[0], v.inputs[1]); L.new(v.outputs[0], ip.inputs['Scale'])
    timed(o, br); show([o], (226, 450))
    for k in range(3):                                                       # shock rings
        w = link(bpy.data.objects.new('ShockRing', me_.data)); w.location = (IMP.x, 0, .03); f0 = 231+k*3
        for i in range(0, 25, 2): r = 3+i*(5.2-k*.9); w.scale = (r, r, max(.01, (6-k*1.5)*(1-i/24))); insert(w, 'scale', f0+i)
        show([w], (f0, f0+24))
    # the crown itself: a thin sheet of water, one shape per frame
    for i in range(10):
        f = 231+i; t = (i+.6)/10; R0 = 3.2+13*t**.75; Hh = 5.2*math.sin(math.pi*min(1, t*.98+.04))**.8; V = []; A_ = 220; K_ = 12
        for j in range(K_+1):
            u = j/K_
            for q in range(A_):
                a = q/A_*math.tau; fing = (.60+.14*math.sin(a*23+1.3+math.sin(a*5))+.16*math.sin(a*37+.4)+.13*math.sin(a*61+math.sin(a*7)*2)); h = Hh*u*(fing if u > .45 else fing*.5+.5*(1 if u < .45 else 1)); rr_ = R0+u*u*(2.2+3.5*t)*(.8+.4*fing); V.append((IMP.x+rr_*math.cos(a), rr_*math.sin(a), max(0, h)))
        o = mesh('Crown', V, [(j*A_+q, j*A_+(q+1) % A_, (j+1)*A_+(q+1) % A_, (j+1)*A_+q) for j in range(K_) for q in range(A_)], water, 180); md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .09*(1-t*.7); show([o], (f, f))

if STAGE >= 1:
    bd = lathe('Bead', [(.5, 0), (.52, .08), (.42, .22), (.24, .31), (.001, .34)], water, None, n_=14); n = 2600; p = np.stack([-FX-50+54*nr.random(n), -45+110*nr.random(n), np.full(n, PZ+.005)], 1); o = scatter('Beads', [bd], p, nr.random(n)*6, np.stack([.12+.75*nr.random(n)**3]*3, 1)*np.array([1, 1.15, .8])); show([o], (1, 80)); o.visible_shadow = False; bd.visible_shadow = False
if STAGE >= 1:
    n = 420; p = np.stack([-FX-51+56*nr.random(n), -30+80*nr.random(n), np.full(n, PZ+.01)], 1); o = scatter('LedgeRings', [link(bpy.data.objects.new('LR', bpy.data.meshes[me_ring]))], p, np.zeros(n), .35+1.1*nr.random(n)); at_ = o.data.attributes.new('ph', 'FLOAT', 'POINT'); at_.data.foreach_set('value', nr.random(n).astype(np.float32)); timed(o, br); show([o], (1, 80)); o.visible_shadow = False
# ----- world -----
wets = [o for o in bpy.data.objects if o.name.startswith(('Splash', 'Crown', 'ShockRing')) and o.type == 'MESH']
if wets: only_light([sbk, sbl], wets)
for l in (sbk, sbl): l.visible_glossy = False
bg = world((.010, .026, .062), 1.0)
wt = sc.world.node_tree; wn_ = wt.nodes.new('ShaderNodeTexNoise'); wn_.inputs['Scale'].default_value = 3.2; wn_.inputs['Detail'].default_value = 7; wr = wt.nodes.new('ShaderNodeValToRGB'); wc = wt.nodes.new('ShaderNodeTexCoord'); wm = wt.nodes.new('ShaderNodeMapping'); wm.inputs['Scale'].default_value = (1, 1, 2.6); wt.links.new(wc.outputs['Generated'], wm.inputs[0]); wt.links.new(wm.outputs[0], wn_.inputs['Vector']); wt.links.new(wn_.outputs[0], wr.inputs[0]); wr.color_ramp.elements[0].position = .36; wr.color_ramp.elements[0].color = (.004, .010, .026, 1); wr.color_ramp.elements[1].position = .70; wr.color_ramp.elements[1].color = (.034, .052, .088, 1); wt.links.new(wr.outputs[0], bg.inputs[0])
roofl = light('RoofLamp', 'AREA', (-1010, -60, PZ+95), (-915, 5, PZ), 0, (1, .84, .66), 14); level(roofl, (1, 42000), (60, 42000), (75, 0)); sc.view_settings.exposure = .95; sc.render.motion_blur_shutter = .35
for f, v in ((1, 1), (244, 1), (256, .28), (330, .28), (352, .45), (372, 1.1), (450, 1.1)): bg.inputs[1].default_value = v; insert(bg.inputs[1], 'default_value', f)

# ----- one camera dives with the key, two more on the street -----
co = curve((1, (-11.5, -9.6, 5.6)), (28, (-11.5, -9.4, 5.6)), (42, (-9.5, -13, 8.5)), (52, (-6, -13.5, 13)), (64, (-2.5, -12.5, 16.5)), (100, (1.5, -11, 15)), (136, (3.0, -13, 11.5)), (162, (2.5, -20, 3.4)), (210, (-3.2, -19, 1.2)), (219, (-3, -18, 2.4)), (225, (-1.5, -16, 9)))
ct = curve((1, (2.2, 1.8, .7)), (28, (2.4, 2, .8)), (44, (2.5, 2.5, -1)), (64, (2, 4, -3)), (110, (1.5, 3, -2)), (162, (0, 0, .3)), (192, (0, 0, .4)), (210, (0, 0, -1.4)), (225, (0, 1, -1)))
cl = curve((1, 40), (42, 32), (70, 25), (130, 27), (165, 45), (212, 45), (225, 30)); cf = curve((1, 5.6), (42, 9), (70, 16), (130, 14), (168, 5.6), (225, 6))
def bake(nm, a, b, pos, tgt, lens, fst, foc=None):
    d = bpy.data.cameras.new(nm); d.sensor_fit = 'VERTICAL'; d.sensor_height = 36; d.clip_end = 200000; d.clip_start = .2; d.dof.use_dof = True; o = link(bpy.data.objects.new(nm, d)); o.rotation_mode = 'QUATERNION'; pq = None
    for f in range(a, b+1):
        p, t = Vector(pos(f)), Vector(tgt(f)); q = (t-p).to_track_quat('-Z', 'Y'); q = -q if pq and pq.dot(q) < 0 else q; pq = q; o.location = p; o.rotation_quaternion = q; d.lens = float(lens(f)); d.dof.aperture_fstop = float(fst(f))/100; d.dof.focus_distance = (Vector(foc(f) if foc else t)-p).length
        insert(o, 'location', f); insert(o, 'rotation_quaternion', f); insert(d, 'lens', f); insert(d.dof, 'aperture_fstop', f); insert(d.dof, 'focus_distance', f)
    mk = sc.timeline_markers.new(nm, frame=a); mk.camera = o; return o
hand = lambda f, s=1: Vector((math.sin(f*.13)*.10, math.sin(f*.17+1)*.08, math.sin(f*.11+2)*.10))*s
bake('Dive', 1, 225, lambda f: key_pos(f)+Vector(co(f))+hand(f), lambda f: key_pos(f)+Vector(ct(f)), lambda f: cl(f)[0], lambda f: cf(f)[0], key_pos)
shake = lambda f: Vector((math.sin(f*2.7), math.sin(f*3.3+1)*.5, math.sin(f*3.9+2)))*(1.1*math.exp(-(f-231)/5) if f >= 231 else 0)
G1 = curve((226, (-9, -31, 3.2)), (246, (-8.4, -29, 3.4)), (262, (-6, -25, 4.6)), (292, (-3.2, -15.5, 5.6)), (335, (-3.0, -15, 5.5)), (350, (-3.6, -17, 5.3)), (375, (-4.4, -19.5, 5.0))); G2 = curve((226, (0, 0, 8.5)), (240, (0, 0, 7.0)), (262, (0, 0, 5.2)), (292, (-.1, 0, 3.9)), (335, (-.1, 0, 3.9)), (375, (.6, 0, 4.6))); GL = curve((226, 27), (246, 28), (292, 42), (335, 42), (375, 40)); GF = curve((226, 9), (250, 6), (292, 4.5), (335, 4.5), (375, 7))
hub = lambda f: Vector((IMP.x, 0, 0))
bake('Impact', 226, 375, lambda f: hub(f)+Vector(G1(f))+hand(f, .7)+shake(f), lambda f: hub(f)+Vector(G2(f))+shake(f)*.4, lambda f: GL(f)[0], lambda f: GF(f)[0], lambda f: hub(f)+Vector((0, -.9, 3.6)))
H1 = curve((376, (-6.2, -22.5, 3.4)), (450, (-2.6, -25, 6.0))); H2 = curve((376, (1.5, 0, 5.0)), (450, (2.5, 0, 5.2))); bake('Hero', 376, 450, lambda f: hub(f)+Vector(H1(f))+hand(f, .7), lambda f: hub(f)+Vector(H2(f)), lambda f: 30, lambda f: 8, lambda f: hub(f)+Vector((0, -.8, 4)))
save('scene.blend' if STAGE == 5 else f'stage{STAGE}.blend'); print('OK')
