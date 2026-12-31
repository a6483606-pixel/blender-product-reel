# args: scale% samples outdir frames(1-150 or 3,40,99) force(0/1) offset (added to the file number, so an end page from another .blend can continue the reel)
import bpy, sys, os, time, json
from devices import use_gpu
HERE = os.path.dirname(os.path.abspath(__file__)); a = sys.argv[sys.argv.index('--')+1:]
def log(*x):
    with open(os.path.join(HERE, 'render.log'), 'a') as h: h.write(' '.join(map(str, x))+'\n')
cfg = json.load(open(os.path.join(HERE, 'reel.json'), encoding='utf8'))
sc = bpy.context.scene; log('DEVICE', use_gpu(sc))
sc.render.resolution_percentage = int(a[0]); sc.cycles.samples = int(a[1])
out = os.path.join(HERE, a[2]); os.makedirs(out, exist_ok=True)
fr = []; off = int(a[5]) if len(a) > 5 else 0
for part in a[3].split(','):
    p = [int(q) for q in part.split('-')]; fr += range(p[0], p[-1]+1)
marks = sorted(sc.timeline_markers, key=lambda m: m.frame)
for f in fr:
    fp = os.path.join(out, f'f{f+off:04d}.png')
    if os.path.exists(fp) and a[4] == '0': continue          # so an interrupted render simply continues
    sc.frame_set(f); sc.camera = [m for m in marks if m.frame <= f][-1].camera
    sc.render.use_motion_blur = f+off not in cfg.get('no_blur', [])
    tmp = os.path.join(out, f'tmp_{f+off:04d}.png'); sc.render.filepath = tmp; t = time.time()
    bpy.ops.render.render(write_still=True); os.replace(tmp, fp)      # a half-written picture never looks finished
    log('DONE', f+off, round(time.time()-t, 1))
