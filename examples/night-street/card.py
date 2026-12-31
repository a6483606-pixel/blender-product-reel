# End page: both sides of the case on wet black stone, with a clear space on top for the name and the price. 75 frames.
from kit import *
import numpy as np, random, math, os, bmesh, bpy
END = 75; setup(END); sc = bpy.context.scene; exec(open(os.path.join(HERE, 'key.py'), encoding='utf8').read()); exec(open(os.path.join(HERE, 'lathe_src.txt'), encoding='utf8').read())
interp('BEZIER')
stone = mat('WetStone', (.018, .019, .022), .20, coat=1); tx(stone, [('plaster', 34, .5), ('asphalt', 20, .25)], ao=0, ramt=.25); bsdf(stone).inputs['Coat Roughness'].default_value = .04
mesh('Floor', [(-90, -60, 0), (90, -60, 0), (90, 60, 0), (-90, 60, 0)], [(0, 1, 2, 3)], stone, 0); wall = mat('Wall', (.05, .06, .075), .95, spec=0); mesh('BackWall', [(-90, 60, -1), (90, 60, -1), (90, 60, 90), (-90, 60, 90)], [(0, 1, 2, 3)], wall, 0)
def unit(x, y, yaw0, yaw1, front):
    r = empty('Unit'); make_key(r); c = make_case(r); r.location = (x, y, 3.52); strap_pose(c['strap'], [-q for q in GROUND] if front else GROUND)
    for f, a in ((1, yaw0), (75, yaw1)): r.rotation_euler = (0, 0, math.radians(a)); insert(r, 'rotation_euler', f)
    return r
A = unit(-3.35, 0, 30, 17, True); B = unit(3.55, 1.6, 180+2, 180-13, False); bsdf(icon).inputs['Emission Strength'].default_value = 1.1
water = mat('Water', (.95, .98, 1), .02); b = bsdf(water); b.inputs['Transmission Weight'].default_value = 1; b.inputs['IOR'].default_value = 1.33
nr = np.random.default_rng(3); bd = lathe('Bead', [(.5, 0), (.52, .08), (.42, .22), (.24, .31), (.001, .34)], water, None, n_=14); bd.location = (0, 60, -50)
for i in range(420):
    x, y = nr.uniform(-15, 15), nr.uniform(-16, 14)
    if min(math.hypot(x+3.35, y), math.hypot(x-3.55, y-1.6)) < 3.2: continue
    o = link(bpy.data.objects.new('B', bd.data)); s = .10+.75*nr.random()**3; o.location = (x, y, .005); o.scale = (s, s*1.1, s*.8); o.rotation_euler = (0, 0, nr.uniform(0, 6))
world((.02, .03, .05), .6)
light('Key', 'AREA', (-16, -24, 26), (0, 0, 3), 9500, (.93, .96, 1), 18, 26); light('RimW', 'AREA', (22, 16, 14), (0, 0, 4), 8500, (1, .58, .26), 6, 36); light('RimB', 'AREA', (-22, 16, 14), (0, 0, 4), 8000, (.25, .60, 1), 6, 36); light('Top', 'AREA', (0, 4, 34), (0, 0, 0), 5200, (1, 1, 1), 26, 8); light('Low', 'AREA', (6, -30, 5), (0, 0, 4), 1500, (1, .95, .9), 20, 6)
gl = light('Sweep', 'AREA', (-26, -14, 14), (0, 0, 5), 0, (1, 1, 1), 3, 26)
for f, x, e in ((1, -26, 0), (12, -18, 9000), (40, 18, 9000), (50, 26, 0)): gl.location.x = x; insert(gl, 'location', f); gl.data.energy = e; insert(gl.data, 'energy', f)
back = light('Back', 'SPOT', (0, 20, 3), (0, 60, 13), 60000, (.10, .34, .70)); back.data.spot_size = 1.9; back.data.spot_blend = 1; back.data.shadow_soft_size = 3; back.visible_glossy = False
sc.view_settings.exposure = .25
cam('Card', 1, 46, 7.1, [(1, (.4, -33, 8.2), (.1, .2, 6.1), 32.2), (75, (-.4, -30.5, 7.4), (.1, .2, 5.8), 29.8)])
save('card.blend')
