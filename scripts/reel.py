#!/usr/bin/env python3
"""One command line for the whole reel. Run it inside a project folder made with `new`.

  python reel.py new <folder>          copy the kit and the sample scene into a new project folder
  python reel.py doctor                check Blender, ffmpeg and numpy
  python reel.py textures [names]      make the seamless texture sets (tex/)
  python reel.py sky                   make the cloudy sky HDRI (hdri/sky.exr)
  python reel.py build [script]        run scene.py (or another script) in Blender -> scene.blend
  python reel.py render FRAMES         e.g. 1-150 or 3,40,99   [--scale 100] [--samples 48] [--out frames] [--force] [--blend end.blend] [--offset 450]
  python reel.py sfx find metal click  search 320 free sound effects (wyzowl/sfx-kit, CC0)
  python reel.py sfx get               download the ones reel.json uses -> sfx/
  python reel.py run SCRIPT [args]     run another Blender script on scene.blend (e.g. an end card)
  python reel.py sheet [folder]        contact sheet of a folder of frames -> sheet.png
  python reel.py finish                frames + glow + grade + captions + sound -> reel.mp4
  python reel.py check                 size, length, frame count, sound level, unexpected jumps -> check_sheet.png
  python reel.py live                  watch frames arrive in a browser, http://127.0.0.1:8765/live.html
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, time
SRC = os.path.dirname(os.path.abspath(__file__)); W = os.getcwd(); WIN = os.name == 'nt'
P = lambda *a: os.path.join(W, *a)
def die(m): sys.exit('ERROR: '+m)
def cfg():
    if not os.path.exists(P('reel.json')): die('no reel.json here. Make a project with: python reel.py new <folder>')
    return json.load(open(P('reel.json'), encoding='utf8'))

def find_blender():
    c = [os.environ.get('BLENDER'), shutil.which('blender')]
    if WIN:
        c += sorted(glob.glob(os.path.expandvars(r'%ProgramFiles%\Blender Foundation\*\blender.exe')), reverse=True)
        c += [os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\WindowsApps\blender-launcher.exe')]
    else: c += ['/Applications/Blender.app/Contents/MacOS/Blender', '/snap/bin/blender']
    return next((x for x in c if x and os.path.lexists(x)), None)

def blender(script, *args, blend=None):
    b = find_blender() or die('Blender not found. Install it from blender.org, or set BLENDER to the program file.')
    a = ['-b']+([P(blend)] if blend else [])+['-P', P('job.py'), '--', script, *map(str, args)]
    err = P('job.err'); open(err, 'w').write('Blender stopped before the script finished.\n')
    if WIN and 'launcher' in os.path.basename(b).lower():      # the launcher returns at once, so let PowerShell wait for the whole process tree
        q = lambda s: "'"+s.replace("'", "''")+"'"
        subprocess.run(['powershell', '-NoProfile', '-Command', f'Start-Process {q(b)} -ArgumentList {",".join(q(chr(34)+x+chr(34)) for x in a)} -Wait -NoNewWindow'])
    else: subprocess.run([b, *a], stdout=open(P('blender.log'), 'w'), stderr=subprocess.STDOUT)
    e = open(err, encoding='utf8').read()
    if e: die('Blender script failed:\n'+e)

def ff(*a, **k): return subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error', '-y', *a], cwd=W, check=True, **k)

def new(o):
    d = os.path.abspath(o.folder)
    if os.path.exists(os.path.join(d, 'scene.py')): die('that folder already has a scene.py')
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(SRC, '*.*')): shutil.copy(f, d)
    for f in glob.glob(os.path.join(SRC, 'template', '*.*')): shutil.copy(f, d)
    print('Project ready:', d)
    if WIN and len(d) > 150: print('WARNING: this path is long. Windows tools fail past 260 characters, so a shorter folder is safer.')

def doctor(o):
    ok = True
    for n, v in (('Blender', find_blender()), ('ffmpeg', shutil.which('ffmpeg')), ('ffprobe', shutil.which('ffprobe'))): print(f'{n:8}', v or 'MISSING'); ok &= bool(v)
    try: import numpy; print('numpy   ', numpy.__version__)
    except ImportError: print('numpy    MISSING  (pip install numpy)'); ok = False
    print('All good' if ok else 'Install what is missing first'); sys.exit(not ok)

def textures(o): subprocess.run([sys.executable, 'textures.py', *o.names], cwd=W, check=True)
def sky(o): blender('sky.py', o.width, o.samples, o.seed, o.sun_az, o.sun_el); print('hdri/sky.exr ready, look at hdri/preview.png')
def build(o): t = time.time(); blender(o.script); print(f'{o.script} built in {time.time()-t:.0f} s')
def render(o):
    if not os.path.exists(P(o.blend)): die(f'no {o.blend} yet, run build first')
    if o.blend == 'scene.blend' and os.path.exists(P('scene.py')) and os.path.getmtime(P('scene.py')) > os.path.getmtime(P('scene.blend')): print('NOTE: scene.py is newer than scene.blend, did you forget to build?')
    t = time.time(); blender('render.py', o.scale, o.samples, o.out, o.frames, int(o.force), o.offset, blend=o.blend); print(f'done in {time.time()-t:.0f} s, frames in {o.out}/')
def run(o): blender(o.script, *o.args, blend=o.blend); print('done')
def sheet(o):
    f = sorted(glob.glob(P(o.folder, 'f*.png'))) or die('no frames in '+o.folder); step = max(1, -(-len(f)//o.max)); f = f[::step]; col = min(len(f), o.cols)
    open(P('sheet.txt'), 'w', encoding='utf8').write(''.join("file '%s'\n" % x.replace('\\', '/').replace("'", "'\\''") for x in f))
    ff('-f', 'concat', '-safe', '0', '-i', 'sheet.txt', '-vf', f'scale={o.width}:-1,tile={col}x{-(-len(f)//col)}', '-frames:v', '1', '-update', '1', 'sheet.png'); os.remove(P('sheet.txt')); print('sheet.png:', ', '.join(os.path.basename(x)[1:5] for x in f))

def captions(c):
    """reel.json captions -> caps.ass with a quick pop-in. [word](#FF9B1E) colours a word, \\n starts a new line."""
    W_, H_ = c.get('width', 1080), c.get('height', 1920); bgr = lambda h: '&H%s%s%s&' % (h[5:7], h[3:5], h[1:3])
    tm = lambda s: '%d:%02d:%05.2f' % (s//3600, s % 3600//60, s % 60)
    font = c.get('font', 'Bahnschrift' if WIN else 'Helvetica Neue' if sys.platform == 'darwin' else 'DejaVu Sans')
    out = f'''[Script Info]
ScriptType: v4.00+
PlayResX: {W_}
PlayResY: {H_}
WrapStyle: 2
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Big,{font},102,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,5,3,5,60,60,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
'''
    for q in c.get('captions', []):
        col = bgr(q.get('color', '#FFFFFF')); tx = re.sub(r'\[([^\]]+)\]\((#[0-9A-Fa-f]{6})\)', lambda m: '{\\c%s}%s{\\c%s}' % (bgr(m[2]), m[1], col), q['text']).replace('\n', '\\N')
        st = '\\pos(%d,%d)\\fs%d\\c%s' % (q.get('x', W_//2), q['y'], q.get('size', 102), col)+('\\bord0\\shad0' if q.get('plain') else '')
        out += 'Dialogue: 0,%s,%s,Big,,0,0,0,,{%s\\fad(60,70)\\fscx82\\fscy82\\t(0,130,\\fscx104\\fscy104)\\t(130,210,\\fscx100\\fscy100)}%s\n' % (tm(q['from']), tm(q['to']), st, tx)
    open(P('caps.ass'), 'w', encoding='utf8').write(out)

KIT = 'https://raw.githubusercontent.com/wyzowl/sfx-kit/main/'
def sfx(o):
    """find: search the kit. get: download every {"type": "file", "id": ...} in reel.json. Only the files that are used, because one big download breaks easily."""
    import urllib.request; from concurrent.futures import ThreadPoolExecutor
    os.makedirs(P('sfx'), exist_ok=True)
    def get(u, p):
        if os.path.exists(p): return
        for i in range(6):
            try: d = urllib.request.urlopen(KIT+u, timeout=60).read(); open(p+'.part', 'wb').write(d); os.replace(p+'.part', p); return
            except OSError as e: err = e; time.sleep(1+i)
        die(f'could not download {u}: {err}')
    get('sounds.json', P('sfx', 'sounds.json')); K = {s['id']: s for s in json.load(open(P('sfx', 'sounds.json'), encoding='utf8'))['sounds']}
    if o.what == 'find':
        hit = [s for s in K.values() if all(w.lower() in ' '.join([s['id'], s['description'], *s['tags'], *s['use_for']]).lower() for w in o.words)]
        for s in hit[:40]: print(f"{s['id']:32}{s['duration']:5.2f} s  {s['description']}")
        print(len(hit), 'found'); return
    ids = sorted({e['id'] for e in cfg().get('sound', []) if e['type'] == 'file'}); no = [i for i in ids if i not in K]
    if no: die('not in the kit: '+', '.join(no))
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda i: get(K[i]['file'], P('sfx', i+'.wav')), ids))
    print(len(ids), 'sounds ready in sfx/')

def finish(o):
    c = cfg(); miss = [f for f in range(1, c['end_frame']+1) if not os.path.exists(P('frames', f'f{f:04d}.png'))]
    if miss: die(f'{len(miss)} frames missing, first ones: {miss[:10]}')
    captions(c); subprocess.run([sys.executable, 'sound.py'], cwd=W, check=True); g = c.get('grade', {})
    v = (f"[0:v]format=gbrp,split[a][b];[b]colorlevels=rimin=.55:gimin=.55:bimin=.55,gblur=sigma=26[g];[a][g]blend=all_mode=screen:all_opacity={g.get('glow', .45)},"
         f"colorbalance=rs={g.get('rs',0)}:gs={g.get('gs',0)}:bs={g.get('bs',0)}:rm={g.get('rm',0)}:bm={g.get('bm',0)}:rh={g.get('rh',0)}:bh={g.get('bh',0)}:pl=1,eq=contrast={g.get('contrast', 1.03)}:gamma={g.get('gamma', 1.06)}:saturation={g.get('saturation', 1.10)},vignette=PI/10,noise=alls=3:allf=t,scale={c.get('width', 1080)}:{c.get('height', 1920)},ass=caps.ass,format=yuv420p[v]")
    ff('-framerate', str(c['fps']), '-start_number', '1', '-i', 'frames/f%04d.png', '-i', 'sound.wav', '-filter_complex', v, '-map', '[v]', '-map', '1:a', '-frames:v', str(c['end_frame']), '-c:v', 'libx264', '-preset', 'medium', '-crf', str(g.get('crf', 16)),
       '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', 'reel.mp4'); print('reel.mp4', round(os.path.getsize(P('reel.mp4'))/1e6, 1), 'MB')

def check(o):
    import numpy as np
    c = cfg(); bad = []; f = 'reel.mp4'
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', f], cwd=W, capture_output=True, check=True).stdout)['streams']
    v = next(s for s in j if s['codec_type'] == 'video'); a = next((s for s in j if s['codec_type'] == 'audio'), None)
    print(f"video {v['width']}x{v['height']}, {v['nb_frames']} frames, {float(v['duration']):.2f} s | audio {a['codec_name']+' '+a['duration'][:5]+' s' if a else 'NONE'}")
    if int(v['nb_frames']) != c['end_frame']: bad.append('frame count differs from reel.json')
    if (v['width'], v['height']) != (c.get('width', 1080), c.get('height', 1920)): bad.append('wrong size')
    if not a: bad.append('no sound')
    else:
        r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-vn', '-af', 'volumedetect', '-f', 'null', '-'], cwd=W, capture_output=True, text=True).stderr; m = re.search(r'mean_volume: (\S+)', r); print('mean volume', m[1], 'dB')
        if float(m[1]) < -40: bad.append('sound is almost silent')
        r = subprocess.run(['ffmpeg', '-hide_banner', '-i', f, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], cwd=W, capture_output=True, text=True).stderr.split('Summary')[-1]; lu = float(re.search(r'I:\s+(\S+)', r)[1]); print('loudness', lu, 'LUFS (aim for about -14), peak', re.search(r'Peak:\s+(\S+)', r)[1], 'dB')
        if not -18 < lu < -11: bad.append('loudness is far from -14 LUFS, change "drive" in reel.json')
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', 'scale=108:192', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], cwd=W, capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.uint8).reshape(-1, 192*108*3).astype(np.float32); d = np.abs(np.diff(x, axis=0)).mean(1); cuts = set(c.get('cuts', [])); flash = set(c.get('flashes', [])); seen = set()
    for i in range(len(d)):
        base = np.median(d[max(0, i-4):i+5])
        if d[i] > 2.2*base+4:
            fr = i+2; seen.add(fr); print(f'jump into frame {fr} ({d[i]:.0f} vs {base:.0f} around it)', 'planned cut' if fr in cuts else 'planned flash' if fr in flash else 'NOT PLANNED')
            if fr not in cuts | flash: bad.append(f'unplanned jump at frame {fr}: look at frames {fr-2}-{fr+2} (caption pop, object popping in, or light snapping)')
    for fr in sorted(cuts-seen): print(f'note: planned cut {fr} is very soft')
    dark = np.array([i for i in np.where(x.mean(1) < 6)[0] if not any(a <= i+1 <= b for a, b in c.get('dark', []))])
    if len(dark): bad.append(f'{len(dark)} almost black frames, first {dark[0]+1}')
    s = max(1, int(np.ceil(c['end_frame']/24))); ff('-i', f, '-vf', f"select='not(mod(n\\,{s}))',scale=300:-1,tile=8x3", '-frames:v', '1', '-update', '1', 'check_sheet.png')
    print('PROBLEMS:\n- '+'\n- '.join(bad) if bad else 'No technical problems.', '\nNow look at check_sheet.png: captions readable, nothing important covered, product recognisable.'); sys.exit(bool(bad))

def live(o):
    print('http://127.0.0.1:8765/live.html'); subprocess.run([sys.executable, '-m', 'http.server', '8765', '--bind', '127.0.0.1'], cwd=W)

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest='c', required=True)
def add(n, *args):
    p = sp.add_parser(n); p.set_defaults(f=globals()[n])
    for a, k in args: p.add_argument(a, **k)
add('new', ('folder', {})); add('doctor'); add('textures', ('names', dict(nargs='*'))); add('build', ('script', dict(nargs='?', default='scene.py'))); add('finish'); add('check'); add('live')
add('sky', *[('--'+n, dict(type=t, default=d)) for n, t, d in (('width', int, 4096), ('samples', int, 64), ('seed', float, 13), ('sun-az', float, -8), ('sun-el', float, 24))])
add('run', ('script', {}), ('args', dict(nargs='*')), ('--blend', dict(default='scene.blend')))
add('render', ('frames', {}), ('--scale', dict(type=int, default=100)), ('--samples', dict(type=int, default=48)), ('--out', dict(default='frames')), ('--blend', dict(default='scene.blend')), ('--offset', dict(type=int, default=0)), ('--force', dict(action='store_true')))
add('sfx', ('what', dict(choices=['find', 'get'])), ('words', dict(nargs='*')))
add('sheet', ('folder', dict(nargs='?', default='frames')), ('--cols', dict(type=int, default=6)), ('--max', dict(type=int, default=24)), ('--width', dict(type=int, default=300)))
if __name__ == '__main__': o = ap.parse_args(); o.f(o)
