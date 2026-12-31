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
