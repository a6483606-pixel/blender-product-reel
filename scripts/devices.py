# picks the best render device Blender can see; falls back to the processor
import bpy
def use_gpu(sc):
    try: p = bpy.context.preferences.addons['cycles'].preferences
    except KeyError: return 'CPU'
    for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
        try: p.compute_device_type = kind
        except TypeError: continue
        (p.refresh_devices if hasattr(p, 'refresh_devices') else p.get_devices)()
        if any(d.type == kind for d in p.devices):
            for d in p.devices: d.use = d.type == kind
            sc.cycles.device = 'GPU'
            try: sc.cycles.denoiser = 'OPTIX' if kind == 'OPTIX' else 'OPENIMAGEDENOISE'
            except TypeError: pass
            return kind
    sc.cycles.device = 'CPU'; return 'CPU'
