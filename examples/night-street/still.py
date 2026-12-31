# one fixed street view for the before/after pictures: still.py -- <engine> <samples> <name>
import bpy, os, sys
from mathutils import Vector
from devices import use_gpu
H = os.path.dirname(os.path.abspath(__file__)); eng, sam, nm = sys.argv[-3:]; sc = bpy.context.scene; sc.frame_set(241)
d = bpy.data.cameras.new('Still'); d.sensor_fit = 'VERTICAL'; d.sensor_height = 36; d.lens = 27; d.clip_end = 200000; o = bpy.data.objects.new('Still', d); sc.collection.objects.link(o); o.location = (-405, -330, 118); o.rotation_euler = (Vector((-215, 420, 178))-o.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = o
for m in list(sc.timeline_markers): sc.timeline_markers.remove(m)
if eng == 'CYCLES': use_gpu(sc); sc.cycles.samples = int(sam)
else:
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = int(sam); sc.render.use_motion_blur = False
    if hasattr(sc.eevee, 'use_raytracing'): sc.eevee.use_raytracing = True
os.makedirs(os.path.join(H, 'stages'), exist_ok=True); sc.render.filepath = os.path.join(H, 'stages', nm); bpy.ops.render.render(write_still=True)
