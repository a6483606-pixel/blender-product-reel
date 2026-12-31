# Makes hdri/sky.exr: physical sky + real volumetric clouds, rendered once to a 360 degree HDRI.
# Run through:  python reel.py sky [--width 4096] [--samples 64] [--seed 13] [--sun-az -8] [--sun-el 24]
import bpy, sys, os, math, traceback, time
H=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]
def log(*x): open(os.path.join(H,'sky.log'),'a').write(' '.join(map(str,x))+'\n')
SEEDX=float(a[2])
AZ,EL=math.radians(float(a[3])),math.radians(float(a[4]))      # azimuth 0 = straight ahead (+y); a low sun gives long shadows and beams
os.makedirs(os.path.join(H,'hdri'),exist_ok=True)
try:
    t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    w=bpy.data.worlds.new('S'); sc.world=w; w.use_nodes=True; N,L=w.node_tree.nodes,w.node_tree.links; N.clear()
    o=N.new('ShaderNodeOutputWorld'); bg=N.new('ShaderNodeBackground'); s=N.new('ShaderNodeTexSky'); log('types',[i.identifier for i in s.bl_rna.properties['sky_type'].enum_items])
    s.sky_type='MULTIPLE_SCATTERING'; s.sun_disc=False; s.sun_elevation=EL; s.sun_rotation=AZ
    for k,v in (('air_density',1.0),('aerosol_density',.9),('dust_density',1.6),('ozone_density',1.6)):
        if hasattr(s,k): setattr(s,k,v)
    bg.inputs[1].default_value=.085; L.new(s.outputs[0],bg.inputs[0]); L.new(bg.outputs[0],o.inputs[0])
    # cloud layer, 1 unit = 100 m
    bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,17)); c=bpy.context.object; c.scale=(420,420,9)
    m=bpy.data.materials.new('Cloud'); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; N.clear()
    out=N.new('ShaderNodeOutputMaterial'); v=N.new('ShaderNodeVolumePrincipled'); v.inputs['Color'].default_value=(1,1,1,1); v.inputs['Anisotropy'].default_value=.55; L.new(v.outputs[0],out.inputs['Volume'])
    g=N.new('ShaderNodeNewGeometry')
    def noise(sc_,det,off):
        mp=N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value=off; L.new(g.outputs['Position'],mp.inputs[0]); n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc_; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=.56; L.new(mp.outputs[0],n.inputs['Vector']); return n.outputs[0]
    def mth(op,x,y,z=None):
        n=N.new('ShaderNodeMath'); n.operation=op
        for i,q in enumerate((x,y,z)):
            if q is None: continue
            if isinstance(q,(int,float)): n.inputs[i].default_value=q
            else: L.new(q,n.inputs[i])
        return n.outputs[0]
    sp=N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'],sp.inputs[0]); z=sp.outputs['Z']
    h=mth('DIVIDE',mth('SUBTRACT',z,12.5),9)                                  # 0 cloud base .. 1 top
    big=noise(.034,2,(SEEDX,4,0)); puff=noise(.21,9,(31,8,1))
    base=mth('ADD',mth('MULTIPLY',big,.72),mth('MULTIPLY',puff,.62))
    thr=mth('ADD',.708,mth('MULTIPLY',mth('POWER',h,1.4),.20))                  # flat bases, rounded tops
    d=mth('MULTIPLY',mth('SUBTRACT',base,thr),190); cl=N.new('ShaderNodeClamp'); cl.inputs[2].default_value=14.0; L.new(d,cl.inputs[0])
    edge=mth('MINIMUM',mth('MULTIPLY',h,12),1); L.new(mth('MULTIPLY',cl.outputs[0],mth('MAXIMUM',edge,0)),v.inputs['Density']); c.data.materials.append(m)
    su=bpy.data.lights.new('Sun','SUN'); su.energy=6.5; su.color=(1,.86,.68); su.angle=.01; so=bpy.data.objects.new('Sun',su); sc.collection.objects.link(so); so.rotation_euler=(math.pi/2-EL,0,math.pi-AZ)
    from mathutils import Vector
    S=Vector((math.sin(AZ)*math.cos(EL),math.cos(AZ)*math.cos(EL),math.sin(EL))); so.rotation_euler=(-S).to_track_quat('-Z','Y').to_euler()
    cam=bpy.data.cameras.new('P'); cam.type='PANO'
    try: cam.panorama_type='EQUIRECTANGULAR'
    except Exception: cam.cycles.panorama_type='EQUIRECTANGULAR'
    cam.clip_end=1e5; co=bpy.data.objects.new('P',cam); sc.collection.objects.link(co); co.rotation_euler=(math.pi/2,0,0); sc.camera=co
    r=sc.render; r.engine='CYCLES'; W=int(a[0]); r.resolution_x,r.resolution_y=W,W//2; r.use_border=True; r.use_crop_to_border=False; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=0,1,.49,1
    cy=sc.cycles; cy.device='GPU'; cy.samples=int(a[1]); cy.use_adaptive_sampling=True; cy.adaptive_threshold=.03; cy.use_denoising=True; cy.volume_bounces=5; cy.max_bounces=6
    for k,v_ in (('volume_biased',True),('volume_step_rate',.8),('volume_max_steps',1024)):
        if hasattr(cy,k): setattr(cy,k,v_)
    sys.path.insert(0,H); from devices import use_gpu; use_gpu(sc)
    r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_depth='16'; r.filepath=os.path.join(H,'hdri','sky.exr'); bpy.ops.render.render(write_still=True)
    sc.view_settings.view_transform='AgX'; r.image_settings.file_format='PNG'; r.image_settings.color_depth='8'; bpy.data.images['Render Result'].save_render(os.path.join(H,'hdri','preview.png'),scene=sc)
    import numpy as np
    im=bpy.data.images.load(os.path.join(H,'hdri','sky.exr')); W_,H_=im.size; px=np.empty(W_*H_*4,np.float32); im.pixels.foreach_get(px); px=px.reshape(H_,W_,4)[...,:3]
    up=px[H_//2:]; el=np.linspace(0,90,len(up)); 
    for e0 in (1,5,10,18,30,60): i=int(e0/90*len(up)); log('elev',e0,'front',up[i,W_//2-W_//16:W_//2+W_//16].mean(0).round(3),'all',up[i].mean(0).round(3))
    log('max',px.max()); log('done',round(time.time()-t0,1))
except Exception: log(traceback.format_exc())
