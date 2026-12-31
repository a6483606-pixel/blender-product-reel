# Sample reel, 5 seconds: a cable clip that stops a charger cable sliding off the desk. Replace it with your product.
# Story: problem -> product -> proof + offer. Edit reel.json (captions, sound, cuts) together with the frame numbers here.
from kit import *
END = 150; S1, S2, S3 = 1, 46, 101          # first frame of each shot
setup(END); random.seed(4)
world((.78, .84, .92), .35)

# ---------- materials ----------
desk = mat('Desk', (.33, .19, .10), .5); tx(desk, [('brushed', 26, .5)], gain=1.0)
wall = mat('Wall', (.62, .58, .52), .9); tx(wall, [('plaster', 220, .5)], col=.35, ao=0)
black = mat('PrintBlack', (.022, .022, .025), .5, bump=('layers', 13, .22, .012))      # faint 3D-print layer lines
rubber = mat('Cable', (.82, .82, .80), .45); metal = mat('Plug', (.75, .75, .77), .2, metal=1)
ring_m = mat('Glow', (.05, .6, 1), .4, emit=2.5)

# ---------- set ----------
top = box('DeskTop', (90, 40, 3), (0, 20, -1.5), desk, .5); room = mesh('Wall', [(-150, 60, -260), (150, 60, -260), (150, 60, 90), (-150, 60, 90)], [(0, 1, 2, 3)], wall, 0)
def product(parent):
    """a C shaped clip, 3 cm wide, that grips the desk edge"""
    pr = [(-1.2, -3.6), (-.5, -3.6), (-.5, .15), (3, .15), (3, .7), (.75, .7), (.75, 1.25), (.35, 1.6), (-.35, 1.6), (-.75, 1.25), (-.75, .7), (-1.2, .5)]
    n = len(pr); v = [(x, y, z) for x in (-1.5, 1.5) for y, z in pr]
    o = mesh('Clip', v, [tuple(range(n)), tuple(range(2*n-1, n-1, -1))]+[(i, (i+1) % n, n+(i+1) % n, n+i) for i in range(n)], black, 30, parent)
    b = o.modifiers.new('Bevel', 'BEVEL'); b.width = .08; b.segments = 3; b.limit_method = 'ANGLE'
    slot = box('Slot', (.62, 9, 1.2), (0, 0, 1.75), black, parent=parent); slot.hide_render = slot.hide_viewport = True
    c = o.modifiers.new('Slot', 'BOOLEAN'); c.object = slot; c.operation = 'DIFFERENCE'; return o
fitted = link(bpy.data.objects.new('Fitted', None)); clip1 = product(fitted)
floating = link(bpy.data.objects.new('Floating', None)); clip2 = product(floating); floating.location = (0, -12, 14)
def cable(name, x, y0): 
    e = link(bpy.data.objects.new(name, None)); e.location = (x, 0, 0)
    tube(name+'Wire', catmull([(3, 26, .28), (0, 14, .28), (0, y0+4, .5), (0, y0, 1.35), (0, y0-2.2, .7), (0, y0-3, -1.5), (0, y0-3.1, -5)], 12), .24, rubber, parent=e)
    loft(name+'Plug', [(.75, .35, .12, 0), (.75, .35, .12, .7), (1.1, .7, .2, .72), (1.1, .7, .2, 2.4), (.5, .5, .24, 3)], metal, True, True, (0, y0-3.1, -7.5), parent=e).rotation_euler = (math.pi/2, 0, 0); return e
bad, good = cable('LooseCable', 1.5, 0), cable('HeldCable', 0, 0)

# ---------- hologram ring + mirror for the product shot ----------
holo = link(bpy.data.objects.new('Holo', None)); holo.location = (0, -12, 10.4)
ring = tube('Ring', [(4.6*math.cos(math.radians(a)), 4.6*math.sin(math.radians(a)), 0) for a in range(0, 300, 5)], .045, ring_m, parent=holo)
floor = mirror_floor(10.2, 60)

# ---------- who is on screen when ----------
show([bad.children[0], bad.children[1]], (S1, S2-1)); show([clip1, *good.children], (S3, END)); show([clip2, ring, floor], (S2, S3-1)); show([top, room], (S1, S2-1), (S3, END))

# ---------- movement: the cable slips off, the clip turns, the camera proves it holds ----------
move(bad, 12, (1.5, 0, 0)); move(bad, 30, (1.5, -7, -16)); move(bad, 36, (1.5, -9, -34))
interp('LINEAR'); move(floating, S2, rot=(12, 0, -60)); move(floating, S3-1, rot=(12, 0, 150)); move(holo, S2, rot=(0, 0, 0)); move(holo, S3-1, rot=(0, 0, 140)); interp('BEZIER')
move(good, S3, (0, 0, 0))

# ---------- light: one soft key, one rim, a dark set for the product ----------
key_l = light('Key', 'AREA', (-40, -45, 50), (0, 0, 0), 60000, (1, .95, .88), 30, 30); rim = light('Rim', 'AREA', (45, 25, 40), (0, 0, 0), 30000, (.85, .93, 1), 20, 10)
on(key_l, 60000, (S1, S2-1), (S3, END)); on(rim, 30000, (S1, S2-1), (S3, END))
hk = light('HoloKey', 'AREA', (-12, -30, 22), (0, -12, 14), 0, (.85, .93, 1), 8, 6); hr = light('HoloRim', 'AREA', (9, -3, 20), (0, -12, 14), 0, (.35, .75, 1), 7, 3)
on(hk, 15000, (S2, S3-1)); on(hr, 11000, (S2, S3-1)); only_light([hk, hr], [clip2])
bg = next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[1]; interp('CONSTANT')
for fr, k in ((1, .35), (S2, .004), (S3, .35)): bg.default_value = k; insert(bg, 'default_value', fr)
interp('BEZIER')

# ---------- cameras: cam(name, first frame, lens, f-stop, [(frame, position, looks at)]) ----------
cam('Cam1_Problem', S1, 40, 4, [(S1, (-14, -46, 17), (1, 0, -1)), (S2-1, (-10, -42, 13), (1, 0, -4))])
cam('Cam2_Product', S2, 55, 5.6, [(S2, (-3, -42, 20), (0, -12, 13.6)), (S3-1, (3, -38, 18), (0, -12, 13.6))])
cam('Cam3_Proof', S3, 50, 4, [(S3, (13, -38, 13), (0, 0, -1)), (END, (6, -33, 9), (0, 0, -1))])
save()
