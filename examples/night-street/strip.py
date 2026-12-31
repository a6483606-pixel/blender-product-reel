# the six upgrade steps of one street, side by side -> stages/steps.png
import reel, os, shutil
if not os.path.exists('f.ttf'): shutil.copy(os.environ.get('FONT', 'C:/Windows/Fonts/bahnschrift.ttf'), 'f.ttf')      # elsewhere: set FONT to any .ttf
GR = reel.cfg()['grade']
def chain(t, bloom=True, grade=True):                   # the same bloom and colour grade as "reel.py finish", for one picture
    v = 'format=gbrp,scale=1080:1920'
    if bloom: v += f",split[a][b];[b]colorlevels=rimin=.55:gimin=.55:bimin=.55,gblur=sigma=26[g];[a][g]blend=all_mode=screen:all_opacity={GR['glow']}"
    if grade: v += f",colorbalance=rs={GR['rs']}:gs={GR['gs']}:bs={GR['bs']}:rm={GR['rm']}:bm={GR['bm']}:rh={GR['rh']}:bh={GR['bh']}:pl=1,eq=contrast={GR['contrast']}:gamma={GR['gamma']}:saturation={GR['saturation']},vignette=PI/10"
    return v
L=[('raw0','1  Base street',0,0),('raw1','2  + Procedural instancing',0,0),('raw2','3  + PBR materials and textures',0,0),('raw2','4  + Emissive bloom',1,0),('raw2','5  + Colour grading',1,1),('raw5','6  + Path tracing',1,1)]
for i,(f,t,b,g) in enumerate(L):
    reel.ff('-i',f'stages/{f}.png','-vf',chain(0,b,g),'-frames:v','1','-update','1',f'stages/step{i+1}.png')
    reel.ff('-i',f'stages/step{i+1}.png','-vf',f"scale=720:-1,drawbox=y=0:h=64:color=black@.62:t=fill,drawtext=fontfile=f.ttf:text='{t}':fontsize=36:fontcolor=white:x=22:y=17",'-frames:v','1','-update','1',f'stages/l{i}.png')
reel.ff(*sum([['-i',f'stages/l{i}.png'] for i in range(6)],[]),'-filter_complex','[0][1][2]hstack=3[a];[3][4][5]hstack=3[b];[a][b]vstack','-update','1','stages/steps.png')
