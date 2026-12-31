# End card: studio shot of the pack of 2, reusing the clip model from scene.blend.
# python reel.py run endcard.py 100 48 frames 427-486
import bpy, sys, os, math, traceback
from mathutils import Vector
H=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]
def log(*x): open(os.path.join(H,'endcard.log'),'a').write(' '.join(map(str,x))+'\n')
try:
    face,blade=bpy.data.objects['Clip_Face'],bpy.data.objects['Clip_Blade']
    clipm=face.data.materials[0]; clipm.node_tree.animation_data_clear(); clipm.node_tree.nodes['SCAN'].outputs[0].default_value=500
    sc=bpy.data.scenes.new('EndCard'); 
    def group(nm,s):
        e=bpy.data.objects.new(nm,None); sc.collection.objects.link(e); e.scale=(s,)*3
        for o in (face,blade):
            c=o.copy(); c.animation_data_clear(); c.parent=e; c.matrix_parent_inverse.identity(); c.location=(0,-.75,0); c.rotation_euler=(0,0,0); c.hide_render=c.hide_viewport=False; sc.collection.objects.link(c)
        return e
    A,B=group('ClipA',1.0),group('ClipB',.88)
    m=bpy.data.materials.new('StudioCream'); m.use_nodes=True; b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value=(.74,.62,.49,1); b.inputs['Roughness'].default_value=.38; b.inputs['Specular IOR Level'].default_value=.35
    # seamless backdrop
    prof=[(-30,0),(6,0)]+[(6+6*math.sin(t/12*math.pi/2),6-6*math.cos(t/12*math.pi/2)) for t in range(1,13)]+[(12,40)]
    v=[(x,y,z) for y,z in prof for x in (-40,40)]; me=bpy.data.meshes.new('Backdrop'); me.from_pydata(v,[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(prof)-1)]); me.shade_smooth(); me.materials.append(m)
    sc.collection.objects.link(bpy.data.objects.new('Backdrop',me))
    def L(n,loc,tgt,e,col,sx,sy):
        d=bpy.data.lights.new(n,'AREA'); d.shape='RECTANGLE'; d.size,d.size_y,d.energy,d.color=sx,sy,e,col; o=bpy.data.objects.new(n,d); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    L('Key',(-7,-5,9),(0,0,.8),1500,(1,.95,.88),5,5); L('Rim',(6,5,6),(0,0,.8),1100,(.85,.93,1),4,2); L('Front',(3,-10,3),(0,0,.8),350,(1,1,1),5,3)
    w=bpy.data.worlds.new('EndW'); w.use_nodes=True; next(n for n in w.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.9,.85,.78,1); next(n for n in w.node_tree.nodes if n.type=='BACKGROUND').inputs[1].default_value=.35; sc.world=w
    bpy.context.preferences.edit.keyframe_new_interpolation_type='BEZIER'
    def k(o,fr,loc,rot):
        o.location=loc; o.rotation_euler=[math.radians(q) for q in rot]; o.keyframe_insert('location',frame=fr); o.keyframe_insert('rotation_euler',frame=fr)
    k(A,421,(-.45,-.2,3.3),(38,-6,-95)); k(A,440,(-.45,-.2,1.95),(38,-8,-38)); k(A,492,(-.45,-.2,1.90),(36,-7,-20))
    k(B,421,(.75,.4,.4),(0,0,60)); k(B,440,(.62,.1,.13),(0,0,28)); k(B,492,(.62,.1,.13),(0,0,20))
    c=bpy.data.cameras.new('EndCam'); c.lens=62; c.sensor_fit='VERTICAL'; c.sensor_height=36; o=bpy.data.objects.new('EndCam',c); sc.collection.objects.link(o); sc.camera=o
    c.dof.use_dof=True; c.dof.aperture_fstop=.3
    for fr,p in ((427,(0,-11.6,5.4)),(486,(0,-10.9,5.0))):
        o.location=p; o.rotation_euler=(Vector((0,.2,.85))-Vector(p)).to_track_quat('-Z','Y').to_euler(); c.dof.focus_distance=(Vector((0,-.2,1.0))-Vector(p)).length
        o.keyframe_insert('location',frame=fr); o.keyframe_insert('rotation_euler',frame=fr); c.dof.keyframe_insert('focus_distance',frame=fr)
    r=sc.render; r.engine='CYCLES'; r.fps=30; r.resolution_x,r.resolution_y=1080,1920; r.resolution_percentage=int(a[0]); r.use_motion_blur=True; r.use_persistent_data=True; r.image_settings.file_format='PNG'
    cy=sc.cycles; cy.device='GPU'; cy.samples=int(a[1]); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.use_denoising=True; cy.max_bounces=5
    sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.frame_start,sc.frame_end=427,486
    sys.path.insert(0,H); from devices import use_gpu; use_gpu(sc)
    out=os.path.join(H,a[2]); os.makedirs(out,exist_ok=True)
    fr=range(*[int(q)+i for i,q in enumerate(a[3].split('-'))]) if '-' in a[3] else [int(q) for q in a[3].split(',')]
    bpy.context.window.scene=sc
    for f in fr:
        sc.frame_set(f); r.filepath=os.path.join(out,f'f{f:04d}.png'); bpy.ops.render.render(write_still=True); log('DONE',f)
except Exception: log(traceback.format_exc()); raise
