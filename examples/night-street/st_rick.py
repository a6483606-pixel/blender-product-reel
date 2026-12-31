def rxy(w, l, r, yc, n=6): return [(x, y+yc) for x, y in rr(w, l, r, n)]
def rickshaw(loc):
    e = link(bpy.data.objects.new('AutoRickshaw', None), street); e.location = loc; gr = carpaint('RickGreen', (.01, .20, .07), 0); ye = mat('RickYellow', (.80, .50, .02), .55); g = Geo()
    B_ = [(118, 200, 24, 24, 110), (128, 214, 26, 34, 110), (130, 216, 26, 80, 110), (124, 206, 24, 92, 108)]; C_ = [(122, 170, 20, 92, 92), (120, 166, 24, 150, 92), (114, 158, 30, 168, 92), (90, 130, 30, 178, 92)]; k = 28
    for R_, m_ in ((B_, gr), (C_, ye)):
        V = [(x, y, z) for w_, l_, r_, z, yc in R_ for x, y in rxy(w_, l_, r_, yc)]
        g.raw(m_, V, [(j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i) for j in range(3) for i in range(k)]+[tuple(range(3*k, 4*k))])
    o = g.make('RickBody', e, smooth=True); md = o.modifiers.new('w', 'EDGE_SPLIT'); md.split_angle = math.radians(40)
    box('RickWin', (62, 3, 30), (0, 8.5, 132), glass, 5, e); box('RickPlate', (36, 1.6, 11), (0, .2, 62), yel, .5, e); box('RickBump', (124, 7, 9), (0, 0, 32), clad, 3, e)
    for s in (-1, 1): box('RickTail', (11, 5, 15), (s*50, .5, 76), tail2, 2, e); lathe('RickTyre', [(4, -9), (19, -9), (21, -7), (21, -1), (19, 1), (4, 1)], tyre, e, (s*60, 48, 21)).rotation_euler = (0, s*math.pi/2, 0)
