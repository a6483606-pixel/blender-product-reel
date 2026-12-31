# Aerial opening: the avenue behind us, our own car from outside, and the one-take dive through the glass roof. exec'd inside scene.py before air.py
# ----- street behind the camera car -----
y = 560; i = 50
while y > -5200:
    wd = RS.uniform(1500, 2500); y -= wd; block(KL-450, -1, y, wd-RS.choice((12, 12, 300)), RS.uniform(1000, 1650), 1900, WALLS[(i*2+1) % 6], (1, 0, 2)[i % 3], i); i += 1
y = 860
while y > -5200:
    wd = RS.uniform(1600, 2600); y -= wd; block(KR+450, 1, y, wd-RS.choice((12, 12, 300)), RS.uniform(1000, 1700), 2000, WALLS[(i*5+3) % 6], (2, 1, 0)[i % 3], i); i += 1
g = Geo()
g.box(asph, KL, KR, -9000, Y0, GZ-20, GZ)
for x in (-235, 125, 945, 1245):
    for q in range(14): g.box(paint, x-6, x+6, -8100+q*600, -7800+q*600, GZ, GZ+.35)
for x in (KL+28, M0-28, M1+28, KR-28): g.box(paint, x-6, x+6, -9000, Y0, GZ, GZ+.35)
for x0, x1 in ((KL-450, KL), (KR, KR+450)): g.box(pav, x0, x1, -9000, Y0, GZ-20, GZ+15)
g.box(conc, M0, M1, -9000, Y0, GZ, GZ+18); g.box(grass, M0+22, M1-22, -9000, 940, GZ, GZ+19)
g.box(conc, -60000, KL-450, -9000, Y0, GZ-30, GZ+14); g.box(conc, KR+450, 60000, -9000, Y0, GZ-30, GZ+14)
for x, s in ((KL, 1), (KR, -1), (M0, -1), (M1, 1)):
    for q in range(40): yy = Y0-4000+q*100; g.box(yel if q % 2 else dgry, x-4*s, x+14*s, yy, yy+98, GZ-5, GZ+17)
for q in range(8):
    for x in (KL-150, KR+140): g.box(dgry, x-75, x+75, 800-q*880-75, 800-q*880+75, GZ+15, GZ+18)
g.make('GroundBehind')
for q in range(8): plant(KL-150, 800-q*880); plant(KR+140, 800-q*880-150)
for q in range(5): plant((M0+M1)/2, 300-q*1100, RS.uniform(.55, .68))
vehicle('CarJ', PAINTS[4], tail2, (-415, -330, GZ), parent=street, W=.96, HH=.95); vehicle('CarK', PAINTS[0], tail2, (300, -120, GZ), parent=street, W=.95, HH=.94)
vehicle('CarL', PAINTS[1], tail2, (-50, -960, GZ), parent=street); vehicle('CarM', PAINTS[5], tail2, (310, -900, GZ), parent=street); vehicle('CarN', PAINTS[2], tail2, (-410, -1080, GZ), parent=street, HH=.95)
vehicle('CarO', PAINTS[3], tail2, (800, -900, GZ), math.pi, street); vehicle('CarP', PAINTS[0], tail2, (1100, 1250, GZ), math.pi, street, .95, .94)

for q in range(64):                                    # mid-rise city behind the first row
    s = (-1, 1)[q % 2]; x_ = s*RS.uniform(52, 190)+5; yq = RS.uniform(-10, 330); tower(x_*M, yq*M, RS.uniform(1000, 1900), RS.uniform(1000, 2000), RS.uniform(16, 46)*M*(1 if yq > 90 else .6), RS.choice(('rect', 'rect', 'cham')), RS.randrange(4), RS.choice((fin, whit, dgry, whit)), 620, ((1, 1),), RS.uniform(0, .3), 'none', 1)
# ----- our car from outside (only for the dive) -----
HBLUE = carpaint('HeroBlue', (.008, .085, .36), .30); bsdf(HBLUE).inputs['Roughness'].default_value = .55; bsdf(HBLUE).inputs['Specular IOR Level'].default_value = .25
bpy.data.objects['Bonnet'].data.materials[0] = HBLUE
hero = link(bpy.data.objects.new('HeroCar', None)); hero.location = (CC, -240, GZ)
pano = bpy.data.materials.new('PanoGlass'); pano.use_nodes = True; Np, Lp = nodes_of(pano); pb = bsdf(pano); pb.inputs['Base Color'].default_value = (.006, .008, .010, 1); pb.inputs['Roughness'].default_value = .02; pb.inputs['Specular IOR Level'].default_value = .9
ptr = N_(pano, 'ShaderNodeBsdfTransparent'); ptr.inputs[0].default_value = (.86, .92, .95, 1); pmx = N_(pano, 'ShaderNodeMixShader'); Lp.new(ptr.outputs[0], pmx.inputs[1]); Lp.new(pb.outputs[0], pmx.inputs[2]); Lp.new(pmx.outputs[0], next(n_ for n_ in Np if n_.type == 'OUTPUT_MATERIAL').inputs[0])
def hstack(nm, R_, fm, cap=None, n=8):
    g = Geo(); k = 4*(n+1); V = [(x, y_, z) for w_, l_, r_, z, yc in R_ for x, y_ in rxy(w_, l_, r_, yc, n)]
    for j in range(len(R_)-1):
        for i_ in range(k): g.raw(fm(i_, j), [V[j*k+i_], V[j*k+(i_+1) % k], V[(j+1)*k+(i_+1) % k], V[(j+1)*k+i_]], [(0, 1, 2, 3)])
    if cap: g.raw(cap, V[-k:], [tuple(range(k))])
    o = g.make(nm, hero); b_m = bmesh.new(); b_m.from_mesh(o.data); bmesh.ops.remove_doubles(b_m, verts=b_m.verts, dist=.01); bmesh.ops.recalc_face_normals(b_m, faces=b_m.faces); b_m.to_mesh(o.data); b_m.free(); o.data.shade_smooth(); md = o.modifiers.new('w', 'EDGE_SPLIT'); md.split_angle = math.radians(32); return o
hstack('HeroBody', [(160, 398, 34, 21, 215), (178, 424, 42, 30, 215), (186, 433, 44, 44, 215), (188, 435, 44, 52, 215), (189, 436, 44, 72, 215), (187, 434, 43, 90, 215), (183, 428, 41, 101, 214), (176, 414, 38, 107, 211), (174, 408, 37, 110, 210)], lambda i_, j: clad if j < 3 else HBLUE)
gl_ = lambda i_, j: pano if i_ == 8 else PAINTS[5] if i_ % 9 in (3, 4) else glass
hstack('HeroGlass', [(174, 306, 26, 107, 159), (165, 280, 28, 128, 150), (154, 244, 30, 154, 140), (146, 220, 30, 170, 131)], gl_)
hstack('HeroRoof', [(146, 220, 30, 170, 131), (142, 214, 31, 176, 130), (134, 204, 30, 179.6, 130), (122, 190, 22, 181, 130), (120, 188, 21, 181.2, 130)], lambda i_, j: HBLUE if j < 3 else clad)
hstack('HeroPano', [(120, 188, 21, 181.2, 130), (119, 187, 21, 181.6, 130)], lambda i_, j: pano, pano)
hstack('HeroRear', [(122, 34, 6, 182.4, 52), (120, 32, 6, 183.4, 52)], lambda i_, j: HBLUE, HBLUE)                 # solid rear part of the roof
box('HeroCowl', (164, 22, 4), (0, 306, 111.5), PAINTS[5], 1.5, hero); box('HeroPanoBar', (119, 5, .8), (0, 122, 181.9), clad, .3, hero)
for s in (-1, 1):
    for yw in (80, 352):
        ar = lathe('HeroArch', [(41, 0), (41, 1.6), (34, 1.6)], clad, hero, (s*93.4, yw, 35)); ar.rotation_euler = (0, s*math.pi/2, 0)
        w_ = lathe('HeroTyre', [(20, -22), (33, -22), (35, -19), (35, -2), (33.5, 1), (25.5, 1.6), (24, -.4)], tyre, hero, (s*96, yw, 35)); w_.rotation_euler = (0, s*math.pi/2, 0); rm = lathe('HeroRim', [(24, 1.0), (23, .5), (21.5, -.2), (.5, -.2)], alloy, hero, (s*96, yw, 35)); rm.rotation_euler = (0, s*math.pi/2, 0)
        for q in range(5): a5 = q*math.tau/5; box('HeroSpoke', (4.6, 22, 1.8), (math.sin(a5)*-11, math.cos(a5)*11, .3), alloy, .8, rm, rot=(0, 0, a5))
        lathe('HeroDisc', [(21, -.1), (.5, 0)], clad, rm)
    tube('HeroRail', [(s*67, 38, 178), (s*68.5, 56, 184.5), (s*68.5, 130, 186), (s*67.5, 196, 184.5), (s*66, 214, 177)], 1.7, alloy, parent=hero)
    box('HeroMirror', (23, 11, 15), (s*105, 274, 116), HBLUE, 4.5, hero); box('HeroMirrorBase', (12, 7, 4), (s*92, 276, 110), clad, 1.5, hero)
    box('HeroTail', (32, 9, 8), (s*70, 1.8, 92), tail, 2.5, hero); box('HeroTailV', (8, 10, 30), (s*84, 4, 79), tail, 2.5, hero, rot=(0, 0, s*.35)); box('HeroRefl', (24, 2, 4), (s*64, -1.8, 41), SCOL[0], .8, hero)
    box('HeroHead', (36, 10, 12), (s*66, 429, 82), head2, 3, hero)
    for yh in (128, 226): box('HeroHandle', (1.6, 21, 3.4), (s*93.6, yh, 92), alloy, .7, hero)
    box('HeroCrease', (1.2, 250, 1.4), (s*94.4, 215, 72), alloy, .5, hero)
box('HeroLed', (112, 3, 2.4), (0, -1.4, 93), tail, .8, hero); box('HeroGarnish', (124, 3, 8), (0, -1.2, 85), clad, 1, hero); box('HeroPlate', (50, 1.6, 12), (0, -3.6, 68), plate_, .6, hero); text('HeroNum', 'DEMO 01', 9.5, (0, -4.8, 64.6), ink, hero, 'bahnschrift.ttf')
box('HeroBump', (172, 9, 19), (0, .3, 39), clad, 4, hero); box('HeroSkid', (96, 5, 9), (0, -3.4, 31), alloy, 2, hero); box('HeroSpoiler', (128, 28, 4), (0, 16, 176), HBLUE, 1.6, hero, rot=(.10, 0, 0)); box('HeroBrake3', (36, 2, 1.8), (0, 1.6, 172), tail, .4, hero)
loft('HeroFin', [(5, 1.2, .5, 0), (4.4, 7.4, .5, 1)], clad, True, True, (0, 40, 187), 40, hero)

# ----- one take: skyline, dive, through the roof, driver's seat -----
def sm(a, b, t): t = min(1, max(0, (t-a)/(b-a))); return t*t*(3-2*t)
def lp(a, b, t): return Vector(a)*(1-t)+Vector(b)*t
EYE = Vector(eye); D0 = 3900.0; PASS = PASS2 = None; keys_ = []
for f in range(1, CUT0+1):
    t = (f-1)/(CUT0-1); u = .16*t+.84*(t*t*(3-2*t)); d_ = D0*((math.exp(-5.3*u)-math.exp(-5.3))/(1-math.exp(-5.3)))          # height shrinks by a steady ratio, so it feels like one even zoom
    far = sm(150, 1400, d_); dr = lp((0, -.16, 1), (.075, -.74, .67), far).normalized(); p_ = EYE+dr*d_
    a_ = lp((CC+10, 0, 30), (120, 3600, 1750), sm(1500, 3900, d_)**.8); a_ = lp(look, a_, sm(25, 330, d_))                       # aim: skyline -> our roof -> dashboard
    keys_.append((f, p_, a_, max(40, (Vector((CC, -60, 60))-p_).length) if d_ > 120 else 78, 22+2*far))
    if PASS is None and p_.z < 88: PASS = f
    if PASS2 is None and p_.z < 62: PASS2 = f
c0 = cam('Cam0_Aerial', 1, 24, 8, keys_)
for fc in [fc_ for ad in (c0.animation_data, c0.data.animation_data) for ly in ad.action.layers for st_ in ly.strips for cb in st_.channelbags for fc_ in cb.fcurves]:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
for fr, k_ in ((1, 1), (PASS-13, 1), (PASS-3, .12)): pmx.inputs[0].default_value = k_; pmx.inputs[0].keyframe_insert('default_value', frame=fr)
top_ = []          # seat backs, rear bench and floor: only needed when looking down through the roof
for cx_ in (WX, 2*CC-WX):
    q_ = loft('TopSeatBack', [(50, 62, 9, 0), (52, 64, 10, 3), (52, 64, 10, 10), (46, 58, 9, 14)], seatm, True, True, (cx_, 0, 0), 60); q_.location = (cx_, -103, 21); q_.rotation_euler = (math.radians(-14) , 0, math.pi); top_.append(q_)
    q_ = loft('TopHeadrest', [(25, 17, 6, 0), (27, 19, 7, 3), (27, 19, 7, 8), (23, 15, 6, 11)], seatm, True, True, (cx_, 0, 0), 60); q_.location = (cx_, -113, 62); q_.rotation_euler = (math.radians(-10), 0, math.pi); top_.append(q_)
q_ = box('TopRearSeat', (132, 50, 16), (CC, -176, -10), seatm, 6); top_.append(q_); q_ = box('TopRearBack', (134, 14, 60), (CC, -207, 22), seatm, 6, rot=(math.radians(12), 0, 0)); top_.append(q_); top_.append(box('TopFloor', (176, 130, 2), (CC, -160, -45), carpet, .3))
hero_parts = [o for o in sc.objects if o.name.startswith('Hero') and o.type != 'EMPTY']; inner = roof+[o for o in sc.objects if o.name.startswith('APillar')]
for objs, seq in ((hero_parts+top_, ((1, False), (PASS, True))), (inner, ((1, True), (PASS+3, False)))):
    for o in objs:
        for fr, h in seq: o.hide_render = h; o.keyframe_insert('hide_render', frame=fr); o.hide_viewport = h; o.keyframe_insert('hide_viewport', frame=fr)
for o in inner:          # the lining, mirror and pillars settle in from above the frame instead of popping on
    for fr in range(PASS+2, PASS+13): o.delta_location.z = 34*(1-sm(PASS+2, PASS+12, fr)); o.keyframe_insert('delta_location', index=2, frame=fr)
open(os.path.join(HERE, 'aerial.log'), 'w').write(f'pass {PASS} {PASS2}\n'+'\n'.join(f'{k[0]} {tuple(round(q) for q in k[1])}' for k in keys_[::5]))
