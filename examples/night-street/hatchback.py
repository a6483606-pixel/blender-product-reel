# Compact hatchback modelled from reference photos: hexagon grille with honeycomb mesh, swept-back lamps with an L-shaped light, black pillars, floating roof.
# exec'd after key.py + st_base.py. Front bumper at y=0 facing -y, ground z=0, 384 x 173 x 153 cm. No maker's badge.
from mathutils.bvhtree import BVHTree
cglass = M_('CarGlass', (.010, .012, .015), .03, coat=1); cblk = M_('CarBlackGloss', (.010, .010, .011), .12, coat=1); clad = M_('CarCladding', (.020, .020, .022), .55, 0, [('plastic', 9, .6)], dict(ao=0, col=.2, ramt=.2)); tyre = M_('Tyre', (.016, .016, .016), .78, 0, [('plastic', 14, .8)], dict(ao=0, col=.2, ramt=.1)); alloy = M_('Alloy', (.55, .56, .58), .22, 1); lens = M_('LampLens', (.05, .055, .06), .03, coat=1, spec=.9); refl = M_('LampChrome', (.72, .74, .78), .10, 1)
platem = M_('PlateWhite', (.80, .80, .76), .45); pinkk = M_('PlateInk', (.01, .01, .01), .5)
def carbody(paint, E, name='Car', parent=None):
    """E = dict(head, drl, amber, tail) emissive materials"""
    e = empty(name, parent)
    ST = [(-1.2, 40, 40, 52, 47), (0, 52, 33, 60, 52), (2.5, 61, 26, 67, 58), (6, 67, 21.5, 72, 63), (12, 73, 19, 76.5, 68), (22, 78.5, 18, 81, 73), (38, 82.5, 17.5, 86, 78), (60, 85, 17, 91, 83), (85, 86, 17, 96, 87), (105, 86.3, 17, 99.5, 89.5), (150, 86.5, 17, 101, 91), (210, 86.5, 17, 102, 92.5), (270, 86.8, 17, 103, 94.5), (310, 87, 17.5, 104, 96), (340, 85.5, 19, 104, 96), (360, 82, 22, 102, 93), (373, 76, 27, 97, 87), (380, 68, 33, 89, 79), (383.5, 56, 42, 78, 70)]
    def sec(y, w, zb, zt, zs):
        zm = zb+(zs-zb)*.55; P = [(0, zb), (.62*w, zb), (.90*w, zb+1.5), (.972*w, zb+8), (1.0*w, zm-6), (.995*w, zm+6), (.975*w, zs-5), (.925*w, zs), (.80*w, zs+(zt-zs)*.45), (.52*w, zt-(zt-zs)*.18), (.25*w, zt-(zt-zs)*.03), (0, zt)]
        c = catmull(P, 4); return [Vector((p.x, y, p.y)) for p in c]
    ys = [s[0] for s in ST]; cols = [catmull([(ys[i], ST[i][k]) for i in range(len(ST))], 5) for k in range(1, 5)]; R = [sec(cols[0][i].x, *[cols[k][i].y for k in range(4)]) for i in range(len(cols[0]))]
    m = len(R[0]); V = []; F = []
    for r_ in R: V += [tuple(p) for p in r_]+[(-p.x, p.y, p.z) for p in r_[-2:0:-1]]
    k = 2*m-2
    for i in range(len(R)-1): F += [(i*k+j, i*k+(j+1) % k, (i+1)*k+(j+1) % k, (i+1)*k+j) for j in range(k)]
    F += [tuple(range(k-1, -1, -1)), tuple(range((len(R)-1)*k, len(R)*k))]
    b = mesh(name+'Body', V, F, paint, 40, e); tree = BVHTree.FromPolygons([Vector(v) for v in V], F)
    b.data.materials.append(clad)
    for y in (80, 325):                                  # wheel wells
        c = lathe(name+'Cut', [(0, -100), (35.5, -100), (35.5, 100), (0, 100)], clad, None, (0, y, 31)); c.rotation_euler = (0, math.pi/2, 0); md = b.modifiers.new('w', 'BOOLEAN'); md.object = c; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; bpy.context.view_layer.objects.active = b; bpy.context.view_layer.update(); bpy.ops.object.modifier_apply(modifier='w'); bpy.data.objects.remove(c)
    def hit(x, z, back=False):
        h = tree.ray_cast(Vector((x, 500 if back else -60, z)), Vector((0, -1 if back else 1, 0)))[0]
        return h.y if h else (372 if back else 60)
    def decal(nm, P, prof, mt, back=False, rings=8, n=72):
        """patch that hugs the body; prof(t) = height above the paint from centre (0) to edge (1)"""
        P = polar(P, n, cen(P)); c = cen(P); v = [(c[0], hit(*c, back)-(prof(0)*(-1 if back else 1)), c[1])]; f = []
        for r_ in range(1, rings+1):
            t = r_/rings
            for x, z in scl(P, t, c): v.append((x, hit(x, z, back)-prof(t)*(-1 if back else 1), z))
        sgn = -1 if back else 1
        f = [(0, 1+(i+1) % n, 1+i)[::-sgn] for i in range(n)]
        for r_ in range(rings-1): f += [(1+r_*n+i, 1+r_*n+(i+1) % n, 1+(r_+1)*n+(i+1) % n, 1+(r_+1)*n+i)[::sgn] for i in range(n)]
        return mesh(nm, v, f, mt, 50, e)
    def line(nm, pts, r, mt, off=.2, back=False, cyc=False): return tube(nm, [(x, hit(x, z, back)-off*(-1 if back else 1), z) for x, z in pts], r, mt, cyc, e)
    def dens(P, n=10, cyc=True): return [(a[0]+(b_[0]-a[0])*i/n, a[1]+(b_[1]-a[1])*i/n) for a, b_ in (zip(P, P[1:]+P[:1]) if cyc else zip(P, P[1:])) for i in range(n)]+([] if cyc else [P[-1]])
    # grille
    G0 = [(-34, 66), (34, 66), (48, 60), (53, 52), (47, 38), (36, 31), (-36, 31), (-47, 38), (-53, 52), (-48, 60)]; GR = chaikin(G0, 2, .2); decal('Grille', GR, lambda t: .5, dark)
    V = []; F = []; hx = 2.5; In = scl(GR, .965, (0, 49))
    for j in range(-9, 10):
        for i in range(-16, 17):
            cx, cz = i*hx*1.9+(j % 2)*hx*.95, 49+j*hx*1.62
            if not inside_(In, cx, cz, .05): continue
            b0 = len(V)
            for rr_, dy in ((hx*1.10, 1.4), (hx*.86, 1.9), (hx*.82, .7)):
                for q in range(6): a = math.pi/6+q*math.pi/3; x, z = cx+rr_*math.cos(a), cz+rr_*math.sin(a)*.94; V.append((x, hit(x, z)-dy, z))
            F += [(b0+r_*6+q, b0+r_*6+(q+1) % 6, b0+(r_+1)*6+(q+1) % 6, b0+(r_+1)*6+q) for r_ in (0, 1) for q in range(6)]
    mesh('GrilleMesh', V, F, cblk, 0, e); line('GrilleTrim', dens(GR, 2), .95, cblk, .8, cyc=True); line('GrilleChrome', dens([(-47, 38), (-36, 30.5), (36, 30.5), (47, 38)], 12, False), .55, alloy, 1.7)
    box('Plate', (50, 1.2, 12), (0, hit(0, 41)-3.6, 41), platem, .8, e); text('PlateTx', 'DEMO', 10.5, (0, hit(0, 41)-4.4, 40.8), pinkk, e, 'bahnschrift.ttf', ext=.1)
    line('Lip', dens([(-66, 27), (-40, 23.5), (40, 23.5), (66, 27)], 14, False), 2.1, clad, .3); decal('LowerIntake', [(-40, 28.5), (40, 28.5), (36, 24.5), (-36, 24.5)], lambda t: .35, dark, rings=4)
    for s in (-1, 1):
        S = lambda P: [(s*x, z) for x, z in P][::s]
        HL = chaikin([(49, 63.5), (52, 71), (62, 77), (73, 80.5), (79.5, 80), (79, 71), (72, 64), (58, 60.5)], 2, .2); decal('LampBowl', S(HL), lambda t: .3, cblk); decal('LampRim', S(scl(HL, .97, cen(HL))), lambda t: .55+.8*(1-t*t), lens)
        line('Drl', dens(S([(53, 65.5), (60, 63), (71, 66.5), (76.5, 72.5)]) if s > 0 else S([(53, 65.5), (60, 63), (71, 66.5), (76.5, 72.5)]), 8, False), .55, E['drl'], 1.5)
        for cx, cz, r_, mt in ((58.5, 69.2, 3.9, 'head'), (67.8, 72.6, 3.1, 'head')):
            y0 = hit(s*cx, cz)-.6; disc('LampBezel', r_+.9, -.9, .6, refl, (s*cx, y0, cz), e, .25); disc('LampEye', r_, -1.6, .6, E[mt], (s*cx, y0, cz), e, .9)
        line('Amber', dens(S([(74, 78.5), (68, 77.6), (61, 75.0)]) if s > 0 else S([(74, 78.5), (68, 77.6), (61, 75.0)]), 8, False), .85, E['amber'], 1.3)
        FB = chaikin([(52, 40), (70, 44), (75, 37), (70, 29), (54, 28.5)], 2, .2); decal('FogBezel', S(FB), lambda t: .6+.5*t, cblk); y0 = hit(s*63, 35.5)-1; disc('FogRing', 5.2, -.8, .5, refl, (s*63, y0, 35.5), e, .3); disc('FogLens', 4.3, -1.3, .5, lens, (s*63, y0, 35.5), e, .8)
        TL = chaikin([(58, 80), (74, 90), (80, 84), (78, 66), (64, 66)], 2, .2); decal('TailLamp', S(TL), lambda t: .6+.8*(1-t*t), E['tail'], True)
        tube('HoodLine', [(s*x, y, tree.ray_cast(Vector((s*x, y, 200)), Vector((0, 0, -1)))[0].z+.02) for x, y in [(50+q*1.35, 14+q*4.6) for q in range(20)]], .28, dark, parent=e)
        tube('HoodCrease', [(s*x, y, tree.ray_cast(Vector((s*x, y, 200)), Vector((0, 0, -1)))[0].z-.15) for x, y in [(30+q*1.1, 12+q*4.6) for q in range(20)]], .5, paint, parent=e)
        for y, zz in ((128, 24), (226, 24), (300, 46)): tube('DoorLine', [(s*(tree.ray_cast(Vector((s*200, y+(z-24)*.05, z)), Vector((-s, 0, 0)))[0].x*s+.02), y+(z-24)*.05, z) for z in range(zz, 92, 4)], .28, dark, parent=e)
        for y in (205, 292): box('Handle', (2.4, 17, 2.8), (s*86.8, y, 82), paint, 1.1, e)
        box('MirrorArm', (12, 5, 3), (s*80, 124, 103), cblk, 1.2, e); q = box('Mirror', (21, 11, 14), (s*94, 124, 108), paint, 5, e, rot=(0, 0, s*.12), seg=5); box('MirrorBase', (20.5, 11.5, 4), (s*94, 124, 102.5), cblk, 1.8, e); box('MirrorAmber', (12, 1.2, 1.4), (s*97, 118.3, 107), E['amber'], .5, e)
        tube('APillar', [(s*71.8, 89, 92), (s*68.8, 110.5, 105), (s*62.2, 142.3, 125), (s*56, 166, 140), (s*52.8, 176.8, 146)], 2.3, cblk, parent=e); tube('RoofRail', [(s*56.5, 176, 148.4), (s*53.5, 200, 151), (s*53, 300, 150), (s*55, 326, 147)], .8, cblk, parent=e)
        box('Sill', (5, 190, 6), (s*84.5, 203, 21), clad, 2, e); tube('Wiper', [(s*38-26, 94, 100.5), (s*38-6, 97, 102), (s*38+30, 101, 104.5)], .7, clad, parent=e)
        for y in (80, 325):
            x_ = s*85.5; a1 = [(36.5*math.cos(a), 31+36.5*math.sin(a)) for a in [math.radians(q) for q in range(-14, 195, 8)]]; tube('ArchLip', [(s*(86.2-.012*abs(z-60)**1.35), y+dy, z) for dy, z in a1], 1.5, clad, parent=e)
            w = lathe('Tyre', [(20, -20), (28, -20.5), (30.6, -18), (30.8, -3), (29.4, .3), (27, 1.2), (22.5, .8), (21.4, -.6), (21.6, -16)], tyre, e, (x_-s*1.5, y, 31)); w.rotation_euler = (0, s*math.pi/2, 0)
            rm = lathe('Rim', [(21.6, .6), (20.9, .7), (20.2, -.5), (19.6, -11), (6, -12), (.5, -12)], cblk, e, (x_-s*1.5, y, 31)); rm.rotation_euler = (0, s*math.pi/2, 0); lathe('Lip', [(21.8, .5), (21.2, 1.1), (20.4, .4)], alloy, rm); lathe('Hub', [(5.4, -2), (5.0, -.4), (3.2, 0), (.2, .1)], alloy, rm)
            for q in range(5):
                for dq in (-.17, .17): a = q*math.tau/5+dq; box('Spoke', (2.3, 17, 2.4), (-math.sin(a)*11.8, math.cos(a)*11.8, -1.2), alloy, .7, rm, rot=(0, 0, a-dq*.35))
            lathe('BrakeDisc', [(14, -9), (13.6, -8.6), (5, -8.6)], alloy, rm)
    # greenhouse: all black glass and pillars, body-colour roof on top
    def st(L_, mt, cap):
        n = 7; k = 4*(n+1); V = [(x, y+(y0+y1)/2, z) for z, y0, y1, hw, r_ in L_ for x, y in rr(2*hw, y1-y0, r_, n)]; F = [(j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i) for j in range(len(L_)-1) for i in range(k)]
        if cap: F.append(tuple(range(len(V)-k, len(V))))
        return mesh('Cabin', V, F, mt, 60, e)
    st([(92, 82, 352, 78.5, 24), (105, 104, 351, 75.5, 24), (125, 136, 345, 68.5, 23), (140, 160, 337, 62, 22), (146, 171, 332, 58.8, 22)], cglass, False); st([(145.5, 169.5, 334, 59.6, 22), (148.5, 175, 331, 57.4, 23), (151, 186, 322, 52, 25), (152.6, 204, 305, 42, 26), (153.2, 225, 285, 26, 20)], paint, True)
    box('Spoiler', (108, 24, 3), (0, 340, 146.5), paint, 1.3, e, rot=(-.10, 0, 0)); box('BrakeLine', (30, 1.4, 1.4), (0, 351.5, 145.2), E['tail'], .4, e); box('RearBump', (150, 10, 13), (0, 377, 32), clad, 4, e); box('RearPlate', (50, 1.2, 12), (0, 385.2, 60), platem, .6, e); tube('Antenna', [(0, 305, 152), (0, 325, 166)], .4, clad, parent=e)
    return e
