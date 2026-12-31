# The product, measured from product photos. exec'd inside a scene. Units cm. Front (buttons) = -y, blade = +z, strap = -z.
import os
STAGE = int(os.environ.get('STAGE', 5))       # 0 base, 1 +instancing, 2 +PBR, 3 +bloom, 4 +grade, 5 +path tracing
def M_(name, col, rough=.5, metal=0, tex=None, tkw={}, **k):
    m = mat(name, col, rough, metal=metal, **k)
    if tex and STAGE >= 2: tx(m, tex, **tkw)
    return m
gun = M_('Gunmetal', (.205, .188, .182), .17, 1); gun2 = M_('GunmetalSatin', (.16, .148, .145), .30, 1, [('brushed', 2.2, .10)], dict(ao=0, col=.25, ramt=.16)); chrome = M_('RimChrome', (.74, .74, .76), .10, 1)
sil = M_('SiliconeBlack', (.013, .013, .014), .50, 0, [('plastic', 1.6, .35)], dict(ao=0, col=.2, ramt=.18)); sil2 = M_('SiliconePad', (.017, .017, .019), .42, 0, [('plastic', 1.2, .30)], dict(ao=0, col=.2, ramt=.18))
sblue = M_('StripeLightBlue', (.075, .42, .62), .42); snavy = M_('StripeNavy', (.012, .045, .20), .42); sred = M_('StripeRed', (.68, .012, .018), .42)
plas = M_('KeyPlastic', (.014, .014, .015), .30, 0, [('plastic', 1.4, .55)], dict(ao=0, col=.2, ramt=.25)); btn = M_('KeyButton', (.10, .10, .105), .55, 0, [('plastic', .9, .5)], dict(ao=0, col=.2, ramt=.2))
steel = M_('BladeSteel', (.60, .59, .57), .24, 1, [('brushed', 1.6, .22)], dict(ao=0, col=.35, ramt=.25)); dark = M_('Recess', (.006, .006, .006), .6)
icon = M_('IconGlow', (.92, .95, .93), .5); bsdf(icon).inputs['Emission Color'].default_value = (.30, 1, .62, 1); iconp = M_('IconPrint', (.55, .55, .56), .5)
badge = M_('BadgeBlack', (.006, .006, .007), .05, coat=1); badgei = M_('BadgeSilver', (.75, .72, .62), .25, 1)

def chaikin(P, k=3, t=.25):
    for _ in range(k):
        Q = []
        for i in range(len(P)): a, b = P[i], P[(i+1) % len(P)]; Q += [(a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t), (b[0]-(b[0]-a[0])*t, b[1]-(b[1]-a[1])*t)]
        P = Q
    return P
def polar(P, n=160, c=(0, 0)):
    out = []
    for i in range(n):
        a = math.tau*i/n; d = (math.cos(a), math.sin(a)); best = 0
        for j in range(len(P)):
            x0, y0 = P[j][0]-c[0], P[j][1]-c[1]; x1, y1 = P[(j+1) % len(P)][0]-c[0], P[(j+1) % len(P)][1]-c[1]; ex, ey = x1-x0, y1-y0; den = d[0]*ey-d[1]*ex
            if abs(den) < 1e-9: continue
            t = (x0*ey-y0*ex)/den; u = (x0*d[1]-y0*d[0])/den
            if t > 0 and -1e-6 <= u <= 1+1e-6: best = max(best, t)
        out.append((c[0]+d[0]*best, c[1]+d[1]*best))
    return out
def clip(P, a, b, c):      # keep a*x+b*z <= c
    out = []
    for i in range(len(P)):
        p, q = P[i], P[(i+1) % len(P)]; fp, fq = a*p[0]+b*p[1]-c, a*q[0]+b*q[1]-c
        if fp <= 0: out.append(p)
        if fp*fq < 0: t = fp/(fp-fq); out.append((p[0]+(q[0]-p[0])*t, p[1]+(q[1]-p[1])*t))
    return out
def scl(P, s, c=(0, 0)): return [(c[0]+(x-c[0])*s, c[1]+(z-c[1])*s) for x, z in P]
def lerp(A, B, t): return [(a[0]+(b[0]-a[0])*(t[i] if hasattr(t, '__len__') else t), a[1]+(b[1]-a[1])*(t[i] if hasattr(t, '__len__') else t)) for i, (a, b) in enumerate(zip(A, B))]
def cen(P):
    A = cx = cz = 0
    for i in range(len(P)): (x0, z0), (x1, z1) = P[i-1], P[i]; k = x0*z1-x1*z0; A += k; cx += (x0+x1)*k; cz += (z0+z1)*k
    return (cx/(3*A), cz/(3*A))
def bev(o, w, seg=2, ang=30): b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'; b.angle_limit = math.radians(ang); return o
def shell(name, layers, m, parent, s=-1, cap=True, smth=32):
    """layers (outline, depth); s=-1 grows toward the front, +1 toward the back"""
    L_ = [(P if s < 0 else P[::-1], s*y) for P, y in layers]; o = outline(name, L_, m, cap, parent, smth); return o
def pad(name, P, y, h, m, parent, s=-1, r=.05, round_=2):
    P = polar(chaikin(P, round_, .12), 96, cen(P)); c = cen(P); w = max(abs(p[0]-c[0]) for p in P); k = 1-r/w
    return shell(name, [(P, y-.12), (P, y+h-r*.7), (scl(P, 1-(r*.35)/w, c), y+h-r*.2), (scl(P, k, c), y+h)], m, parent, s, True, 50)

OUT = polar(chaikin([(-1.65, 2.72), (-2.55, 1.62), (-2.92, .80), (-2.90, -.10), (-2.35, -1.45), (-1.62, -2.62), (-.95, -2.88), (.95, -2.88), (1.62, -2.62), (2.35, -1.45), (2.90, -.10), (2.92, .80), (2.55, 1.62), (1.65, 2.72)], 2, .16))
WIN = polar(chaikin([(-1.62, 1.92), (-1.98, .95), (-1.86, -.35), (-1.30, -1.38), (-.50, -1.86), (.50, -1.86), (1.30, -1.38), (1.86, -.35), (1.98, .95), (1.62, 1.92)], 3, .2))
SCREWS = [(-2.40, .42), (2.40, .42), (-1.38, -2.28), (1.38, -2.28)]

def sy_(z): return .815 if z > 0 else .66
def empty(n, parent=None): return link(bpy.data.objects.new(n, None), parent)
def make_key(parent):
    """the plain two-button key: moulded head with loop, grey buttons, double-cut steel blade"""
    e = empty('Key', parent); H = polar(chaikin([(-1.25, 2.05), (-1.85, 1.35), (-2.0, .3), (-1.7, -.9), (-.85, -1.95), (.0, -2.25), (.85, -1.95), (1.7, -.9), (2.0, .3), (1.85, 1.35), (1.25, 2.05)], 2, .2))
    for s in (-1, 1): shell('KeyHead', [(H, 0), (H, .22), (scl(H, .985), .34), (scl(H, .93), .45), (scl(H, .80), .53), (scl(H, .4), .56)], plas, e, s, True, 50)
    bev(shell('KeySeam', [(scl(H, 1.006), -.02), (scl(H, 1.006), .02)], dark, e, -1, False), .001)
    tube('KeyLoop', [(-.62, 0, -1.75), (-.55, 0, -2.35), (-.2, 0, -2.78), (.2, 0, -2.78), (.55, 0, -2.35), (.62, 0, -1.75)], .20, plas, parent=e).scale = (1, 1.3, 1)
    I = scl(H, .74); L_ = clip(I, 1, 0, .28)
    for P, k in ((clip(L_, 0, -1, -.42), 0), (clip(L_, 0, 1, .30), 1)):
        P = clip(P, 0, -1, 1.0); pad('KeyBtn', P, .54, .07, btn, e, r=.05); c = cen(P); padlock(e, (c[0], -.615, c[1]-.05), .75, k, iconp, .02)
    box('KeyCollar', (1.25, .62, .55), (0, 0, 2.12), plas, .12, e)
    # blade: 6 mm wide, milled groove, asymmetric bitting on both edges, chisel tip
    n = 64; Zs = [1.9+(6.75-1.9)*i/n for i in range(n+1)]; R_ = random.Random(5); cuts = [R_.choice((0, .05, .11, .16)) for _ in range(9)]
    def edge(z, sd):
        if z < 2.9: return .44
        k = (z-2.9)/(6.2-2.9)*8.99; i = min(8, int(max(k, 0))); fr = k-int(k); a = cuts[i]; b_ = cuts[min(8, i+1)]; w_ = .43-(a+(b_-a)*sm(.55, 1, fr))*(1 if sd > 0 else .8)
        if z > 6.2: w_ = min(w_, .10+.33*max(0, (6.75-z)/.55)**.8)
        return w_
    prof = lambda z: [(-edge(z, -1), .045), (-edge(z, -1)+.05, .10), (-.13, .10), (-.09, .045), (.09, .045), (.13, .10), (edge(z, 1)-.05, .10), (edge(z, 1), .045)]
    v, f = [], []
    for z in Zs: q = prof(z); v += [(x, -y, z) for x, y in q]+[(x, y, z) for x, y in q[::-1]]
    for i in range(n): f += [(i*16+j, i*16+(j+1) % 16, (i+1)*16+(j+1) % 16, (i+1)*16+j) for j in range(16)]
    f.append(tuple(range(n*16, n*16+16))); mesh('Blade', v, f, steel, 25, e); return e

def padlock(parent, loc, s, open_, m, r=.034, side=-1):
    """printed padlock symbol, closed or open"""
    e = empty('Lock', parent); e.location = loc; e.scale = (s, s*.35, s)
    if side > 0: e.rotation_euler = (0, 0, math.pi)
    B = [(x, 0, z-.12) for x, z in rr(.56, .42, .06, 4)]; tube('LockBody', B, r, m, True, e)
    a = [(-.17+.34*(1-math.cos(math.pi*i/14))/2 if False else .17*math.cos(math.pi*(1-i/14)), 0, .24+.17*math.sin(math.pi*(1-i/14))) for i in range(15)]
    sh = [(-.17, 0, .10), *a, (.17, 0, .10)] if not open_ else [(-.17, 0, .20), *a, (.17, 0, .10)]
    if open_: sh = [(x-.0, y, z+.05) for x, y, z in sh[1:]]+[(.17, 0, .10)]
    tube('LockShackle', sh, r, m, False, e); disc('LockHole', .055, -.03, .03, m, (0, 0, -.09), e, .005); box('LockSlot', (.045, .06, .12), (0, 0, -.16), m, 0, e); return e

def screw(parent, loc, s, r=.215, m=None):
    e = empty('Screw', parent); e.location = loc; sg = s; h = .10
    g = [(2*r, 2*r, r, 0), (2*r, 2*r, r, sg*h*.6), (2*r*.86, 2*r*.86, r*.86, sg*h), (2*r*.6, 2*r*.6, r*.6, sg*h*1.12)]
    loft('ScrewHead', g if s < 0 else g, m or gun2, True, True, parent=e); loft('ScrewShank', [(r*.9, r*.9, r*.45, 0), (r*.9, r*.9, r*.45, -sg*.55), (.02, .02, .01, -sg*.72)], gun2, parent=e)
    for q in (0, 1): box('ScrewCross', (.24 if q else .055, .05, .055 if q else .24), (0, sg*h*1.02, 0), dark, .012, e)
    return e

def make_case(parent):
    """returns dict of the parts that fly in: front/back silicone, front/back metal, screws, strap"""
    P = {}; n = len(OUT); th = [math.atan2(p[1], p[0]) for p in OUT]
    ft = [.20+.24*sm(-.2, .9, math.cos(a*2-2.2)) for a, p in zip(th, OUT)]
    for s, nm in ((-1, 'F'), (1, 'B')):
        me_ = P['metal'+nm] = empty('Metal'+nm, parent)
        fr = [(OUT, .012), (OUT, .42), (lerp(OUT, WIN, .07), .56), (lerp(OUT, WIN, ft), .64), (lerp(OUT, WIN, [min(.80, q+.10) for q in ft]), .79), (lerp(OUT, WIN, .84), .86), (lerp(OUT, WIN, .92), .83), (lerp(OUT, WIN, .94), .74), (WIN, .74), (WIN, .40)]
        bev(shell('Frame'+nm, fr, gun, me_, s, False, 24), .028, 2, 14); tube('Rim', [(x, s*.785, z) for x, z in lerp(OUT, WIN, .975)], .045, chrome, True, me_)
        box('Lug'+nm, (1.95, .30, .55), (0, s*.40, -2.72), gun, .10, me_)
        for x, z in SCREWS: yy = sy_(z); disc('Seat', .30, -.02, .02, dark, (x, s*(yy-.005), z), me_, .005); lathe_ring('SeatRing', .27, .035, gun, (x, s*(yy+.005), z), me_)
        si = P['sil'+nm] = empty('Sil'+nm, parent); k = scl(WIN, .985)
        shell('Pad'+nm, [(k, .50), (k, .70), (scl(k, .975), .735), (scl(k, .6), .752)], sil, si, s, True, 50)
        shell('Sleeve'+nm, [(scl(WIN, 1.10), .02), (scl(WIN, 1.10), .55), (scl(WIN, 1.0), .60)], sil, si, s, True, 50)
        I = scl(WIN, .90)
        if s < 0:
            L_ = clip(I, 1, 0, .30); P['btn'] = []
            for Q, op in ((clip(L_, -.12, -1, .02), 0), (clip(L_, .12, 1, -.10), 1)):
                b = empty('Btn%d' % op, si); pad('BtnPad', Q, .745, .085, sil2, b, r=.05); c = cen(Q); padlock(b, (c[0]-.02, -.842, c[1]), 1.18, op, icon); P['btn'].append(b)
            pad('SidePad', clip(I, -1, 0, -.42), .745, .05, sil2, si, r=.05)
            tube('Dots', [(.36, -.755, 1.45), (.36, -.755, -1.4)], .012, dark, parent=si)
        else:
            t = .10; band = lambda a, b: clip(clip(I, 1, -t, b), -1, t, -a)
            for a, b, m in ((.10, .44, sblue), (-.07, .07, snavy), (-.44, -.10, sred)): pad('Stripe', band(a, b), .75, .075, m, si, 1, r=.03, round_=1)
            V, F = [], []; d = .235; h = d*math.sqrt(3)/2                      # moulded triangle grip
            for j in range(-10, 11):
                for i in range(-20, 21):
                    for up in (0, 1):
                        cx, cz = i*d+(j % 2)*d/2+up*d/2, j*h+(h/3 if not up else 2*h/3); q = cx-t*cz
                        if -.54 < q < .54 or not inside_(I, cx, cz, .07): continue
                        rd = d*.40; a0 = math.pi/2 if not up else -math.pi/2; T = [(cx+rd*math.cos(a0+k_*math.tau/3), cz+rd*math.sin(a0+k_*math.tau/3)) for k_ in range(3)]; b0 = len(V)
                        V += [(x, .742, z) for x, z in T]+[(cx+(x-cx)*.62, .800, cz+(z-cz)*.62) for x, z in T]; F += [(b0+k_, b0+(k_+1) % 3, b0+3+(k_+1) % 3, b0+3+k_) for k_ in range(3)]+[(b0+3, b0+4, b0+5)]
            mesh('Grip', V, [f_[::-1] for f_ in F], sil2, 0, si)
        P['screw'+nm] = [screw(parent, (x, s*sy_(z), z), s) for x, z in SCREWS]
    P['strap'] = make_strap(parent); return P
def inside_(P, x, z, m):
    P = scl(P, 1-m/1.7); c = False
    for i in range(len(P)):
        (x0, z0), (x1, z1) = P[i], P[i-1]
        if (z0 > z) != (z1 > z) and x < (x1-x0)*(z-z0)/(z1-z0)+x0: c = not c
    return c
def lathe_ring(name, R, r, m, loc, parent): return tube(name, [(R*math.cos(a), 0, R*math.sin(a)) for a in [i/32*math.tau for i in range(32)]], r, m, True, parent, loc)

NB, BL = 8, .40; STRAP_Z = -2.50
def make_strap(parent):
    """silicone strap on 8 little bones, so it can whip and curl; metal clip on the last bone"""
    e = empty('Strap', parent); e.location = (0, 0, STRAP_Z); ad = bpy.data.armatures.new('StrapRig'); arm = link(bpy.data.objects.new('StrapRig', ad), e); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); pb = None
    for i in range(NB+1):
        b = ad.edit_bones.new('b%d' % i); b.head = (0, 0, -i*BL); b.tail = (0, 0, -(i+1)*BL); b.roll = 0; b.parent = pb; b.use_connect = pb is not None; pb = b
    bpy.ops.object.mode_set(mode='OBJECT')
    def strip(name, x0, x1, t, m):
        S = 40; V = []; F = []; pr = [(x0, -t), (x0+.03, -t-.02), (x1-.03, -t-.02), (x1, -t), (x1, t), (x1-.03, t+.02), (x0+.03, t+.02), (x0, t)]
        for i in range(S+1): z = -NB*BL*i/S; V += [(x, y, z) for x, y in pr]
        for i in range(S): F += [(i*8+j, (i+1)*8+j, (i+1)*8+(j+1) % 8, i*8+(j+1) % 8) for j in range(8)]
        F += [tuple(range(8)), tuple(range(S*8+7, S*8-1, -1))]; o = mesh(name, V, F, m, 40, arm); gs = [o.vertex_groups.new(name='b%d' % i) for i in range(NB+1)]
        for vi, (x, y, z) in enumerate(V):
            q = -z/BL-.5; i = max(0, min(NB-1, math.floor(q))); fr_ = max(0, min(1, q-i)); gs[i].add([vi], 1-fr_, 'REPLACE'); gs[i+1].add([vi], fr_, 'REPLACE')
        md = o.modifiers.new('a', 'ARMATURE'); md.object = arm; return o
    strip('StrapBase', -.70, .70, .11, sil); strip('SB', .10, .42, .125, sblue); strip('SN', -.05, .07, .125, snavy); strip('SR', -.38, -.08, .125, sred)
    c = empty('Clip', arm); c.parent_type = 'BONE'; c.parent_bone = 'b%d' % NB; c.rotation_euler = (math.pi/2, 0, 0); bpy.context.view_layer.update(); c.matrix_world = e.matrix_world @ Matrix.Translation((0, 0, -NB*BL+.1))
    box('ClipPlate', (2.05, .46, 2.15), (0, 0, -1.0), gun2, .13, c); box('ClipSlot', (1.5, .48, .10), (0, 0, .03), dark, .02, c); box('ClipEdge', (1.9, .50, .07), (0, 0, -1.98), gun, .03, c)
    for x in (-.50, .50): screw(c, (x, -.24, -.55), -1, .19)
    disc('BadgeRing', .74, -.02, .05, gun, (0, .26, -1.0), c, .02); loft('BadgeDome', [(1.32, 1.32, .66, .29), (1.2, 1.2, .6, .34), (.8, .8, .4, .375), (.3, .3, .15, .385)], badge, False, True, (0, 0, -1.0), 60, c)
    cs = [(-.46, -.06), (-.44, .04), (-.24, .07), (-.10, .17), (.14, .17), (.30, .06), (.45, .02), (.46, -.07)]; tube('BadgeCar', [(-x, .385-.05*(x/.5)**2, -1.0+z) for x, z in cs], .018, badgei, True, c)
    for x in (-.25, .26): lathe_ring('BadgeWheel', .065, .016, badgei, (-x, .378, -1.075), c)
    ring = [(-.70, -2.0), (-.80, -2.35), (-1.02, -3.1), (-1.06, -3.9), (-.92, -4.45), (-.58, -4.80), (.58, -4.80), (.92, -4.45), (1.06, -3.9), (1.02, -3.1), (.80, -2.35), (.70, -2.0)]
    tube('Hook', [(x, 0, z) for x, z in chaikin_open(ring)], .175, gun2, parent=c); tube('HookGate', [(.90, 0, -2.75), (1.03, 0, -3.1), (1.06, 0, -3.9)], .215, gun, parent=c)
    for z in (-2.75, -3.9): disc('HookPin', .085, -.22, .22, chrome, (.90 if z > -3 else 1.06, 0, z), c, .02)
    e['rig'] = arm.name; return e
def chaikin_open(P, k=2):
    for _ in range(k): P = [P[0]]+[q for a, b in zip(P, P[1:]) for q in ((a[0]*.75+b[0]*.25, a[1]*.75+b[1]*.25), (a[0]*.25+b[0]*.75, a[1]*.25+b[1]*.75))]+[P[-1]]
    return P
def strap_pose(strap, angs, fr=None):
    """angs: bend of every bone in degrees, + bends toward the front"""
    arm = bpy.data.objects[strap['rig']]
    for i, a in enumerate(angs):
        b = arm.pose.bones['b%d' % i]; b.rotation_mode = 'XYZ'; b.rotation_euler = (math.radians(a), 0, 0)
        if fr is not None: b.keyframe_insert('rotation_euler', frame=fr)
GROUND = [38, 30, 22, 0, 0, 0, 0, 0, 0]
