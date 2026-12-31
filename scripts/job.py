# Runs inside Blender: job.py -- <script> [args]. Python errors in a background Blender are easy to miss (it still exits with 0,
# and the Microsoft Store build prints nothing at all), so every error is written to job.err for reel.py to show.
import os, sys, traceback
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); err = os.path.join(H, 'job.err')
i = sys.argv.index('--'); script = os.path.join(H, sys.argv[i+1]); sys.argv = sys.argv[:i+1]+sys.argv[i+2:]
try:
    exec(compile(open(script, encoding='utf8').read(), script, 'exec'), {'__file__': script, '__name__': '__main__'})
    open(err, 'w').close()
except BaseException:
    open(err, 'w', encoding='utf8').write(traceback.format_exc())
