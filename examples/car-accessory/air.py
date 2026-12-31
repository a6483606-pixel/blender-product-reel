# sky HDRI, low sun, volumetric air, soft shadows. exec'd inside scene.py after the cameras
N, L = w.node_tree.nodes, w.node_tree.links
for l_ in list(cr.outputs[0].links): L.remove(l_)
et = N.new('ShaderNodeTexEnvironment'); et.image = bpy.data.images.load(os.path.join(HERE, 'hdri', 'sky.exr')); et.image.pack(); mp_ = N.new('ShaderNodeMapping'); mp_.inputs['Rotation'].default_value = (0, 0, -math.pi/2)
L.new(tc.outputs['Generated'], mp_.inputs[0]); L.new(mp_.outputs[0], et.inputs[0]); L.new(et.outputs[0], bg.inputs[0]); tn = N.new('ShaderNodeVectorMath'); tn.operation = 'MULTIPLY'; tn.inputs[1].default_value = (.60, .84, 1.22); L.new(et.outputs[0], tn.inputs[0]); L.new(tn.outputs[0], bg2.inputs[0]); bg2.inputs[1].default_value = SKYCAM; 
for fr_, k_ in ((1, SKYCAM*2.6), (PASS-16, SKYCAM*2.6), (PASS-2, SKYCAM), (END, SKYCAM)): bg2.inputs[1].default_value = k_; bg2.inputs[1].keyframe_insert('default_value', frame=fr_)
w.cycles.sampling_method = 'AUTOMATIC'
AZ, EL = math.radians(-8), math.radians(24); SD = Vector((math.sin(AZ)*math.cos(EL), math.cos(AZ)*math.cos(EL), math.sin(EL)))
sun2 = light('SkySun', 'SUN', SD*1000, (0, 0, 0), 0, (1, .82, .60)); sun2.data.angle = math.radians(1.6)
for fr, k in ((1, 1), (S3-2, 1), (S3+14, 0), (S5-8, 0), (S5, 1), (END, 1)): key(sun2.data, 'energy', SUNE*k, fr)
def under(o, roots):
    while o:
        if o in roots: return True
        o = o.parent
    return False
outside = [street, car, hero]; inlit = bpy.data.collections.new('InteriorLit')
for o in list(sc.objects):
    if o.type in ('MESH', 'CURVE', 'FONT') and not under(o, outside): inlit.objects.link(o)
for nm in ('Sun', 'DoorLight', 'StartFill', 'PanelFill', 'CyanKey'): bpy.data.objects[nm].light_linking.receiver_collection = inlit
hb_ = bpy.data.collections.new('HeroNoBlock')
for o_ in hero_parts: hb_.objects.link(o_)
for co_ in hb_.collection_objects: co_.light_linking.link_state = 'EXCLUDE'
for nm in ('Sun', 'DoorLight', 'StartFill', 'PanelFill', 'CyanKey'): bpy.data.objects[nm].light_linking.blocker_collection = hb_
sun.data.angle = math.radians(9)          # soft shadows
def air(name, a, b, dens, aniso, col, shots):
    m = bpy.data.materials.new(name); m.use_nodes = True; N_a, L_a = m.node_tree.nodes, m.node_tree.links; N_a.clear(); o_ = N_a.new('ShaderNodeOutputMaterial'); v = N_a.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = dens; v.inputs['Anisotropy'].default_value = aniso; v.inputs['Color'].default_value = (*col, 1); L_a.new(v.outputs[0], o_.inputs['Volume'])
    x0, y0, z0 = a; x1, y1, z1 = b; o = mesh(name, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m, 0)
    for fr, h in shots: o.hide_render = h; o.keyframe_insert('hide_render', frame=fr)
    o.display_type = 'BOUNDS'; return o
# shadow caster high above the avenue: lets the sun through in patches, like gaps between tall buildings, so it forms visible shafts
from mathutils import noise as _nz
gv, gf = [], []; hz_, cs = 4500, 60; ox, oy = -hz_*SD.x/SD.z*-1, hz_*SD.y/SD.z
for i in range(-48, 64):
    for j in range(-105, 130):
        x_, y_ = i*cs, j*cs; q_ = _nz.noise(Vector((x_*.0060, y_*.0011, 3.1)))+.35*_nz.noise(Vector((x_*.017, y_*.003, 9.7)))
        if q_ < BEAMT:
            n_ = len(gv); X_, Y_ = x_+hz_*SD.x/SD.z, y_+oy; gv += [(X_, Y_, GZ+hz_), (X_+cs, Y_, GZ+hz_), (X_+cs, Y_+cs, GZ+hz_), (X_, Y_+cs, GZ+hz_)]; gf.append((n_, n_+1, n_+2, n_+3))
gob = mesh('SunGaps', gv, gf, dgry, 0)
for a_ in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter'): setattr(gob, a_, False)
gob.display_type = 'BOUNDS'
beam = light('BeamSun', 'SUN', SD*1000, (0, 0, 0), 0, (1, .84, .62)); beam.data.angle = math.radians(.5)          # lights only the air
for a_ in ('visible_camera', 'visible_diffuse', 'visible_glossy', 'visible_transmission'): setattr(beam, a_, False)
for fr, k in ((1, 1), (S3, 0), (S7-1, 0), (S7, 1)): key(beam.data, 'energy', BEAME*k, fr)
for o_ in sc.objects:
    if o_.type == 'LIGHT' and o_ is not beam: o_.visible_volume_scatter = False                                    # everything else lights only surfaces
blk_c = bpy.data.collections.new('NoGapShadow'); blk_c.objects.link(gob); blk_c.collection_objects[0].light_linking.link_state = 'EXCLUDE'; sun2.light_linking.blocker_collection = blk_c
print('WORLDVIS', [p.identifier for p in w.cycles_visibility.bl_rna.properties] if hasattr(w, 'cycles_visibility') else None)
w.cycles_visibility.scatter = False
for o_ in list(inlit.objects):
    if o_.name.startswith(('MirrorGlass', 'Bonnet')): inlit.objects.unlink(o_)
VIS = ((1, False), (S3, True), (S7, False))
air('StreetAir', (-60000, 215, -140), (60000, 260000, 42000), AIRD, .25, (.86, .93, 1), VIS)
air('SunMist', (-1040, 420, GZ+3), (1990, 7000, 2600), MIST, .74, (1, .95, .88), VIS)
air('AerialMist', (-2700, -1500, GZ+3), (3700, 12000, 4150), 8.5e-6, .74, (1, .95, .88), ((1, False), (PASS-16, True)))
for c_, ks in (('Cam0_Aerial', ((1, 8),)), ('Cam1_RedLight', ((CUT0, 8),)), ('Cam2_Dive', ((S2, 8), (S2+18, 4.0), (S2+31, 2.6))), ('Cam7_GreenLight', ((S7, 8),))):
    d_ = bpy.data.objects[c_].data; d_.clip_end = 400000
    for fr, f_ in ks: d_.dof.aperture_fstop = f_/100; d_.dof.keyframe_insert('aperture_fstop', frame=fr)
sc.cycles.volume_bounces = 0
for k_, v_ in (('volume_biased', True), ('volume_step_rate', 1.0)):
    if hasattr(sc.cycles, k_): setattr(sc.cycles, k_, v_)
