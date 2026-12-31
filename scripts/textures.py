# Seamless texture sets, made from scratch so there is nothing to license. python textures.py [names]; default = all. Each set = <name>_n.png (normal map) + <name>_m.png (R colour variation, G roughness, B height)
import numpy as np, zlib, struct, sys, os
from concurrent.futures import ProcessPoolExecutor
S=2048
def png(p,a):
    a=(np.clip(a,0,1)*255+.5).astype(np.uint8); h,w,_=a.shape; raw=np.empty((h,w*3+1),np.uint8); raw[:,0]=0; raw[:,1:]=a[::-1].reshape(h,-1)
    c=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    open(p,'wb').write(b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress(raw.tobytes(),4))+c(b'IEND',b''))
def norm(x): return (x-x.min())/(x.max()-x.min()+1e-9)
FX=np.fft.rfftfreq(S)*S; FY=np.fft.fftfreq(S)*S; FR=np.hypot(FY[:,None],FX[None])
def noise(r,lo,hi,p=0,ax=None):          # seamless band noise, features S/lo .. S/hi px; ax=(ky,kx) squashes it into fibres
    f=FR if ax is None else np.hypot(FY[:,None]*ax[0],FX[None]*ax[1]); w=np.exp(-(f/hi)**2)*(1-np.exp(-(f/lo)**2))*np.maximum(f,1)**-p; w[0,0]=0
    x=np.fft.irfft2(np.fft.rfft2(r.standard_normal((S,S)))*w,s=(S,S)); return (x/x.std()).astype(np.float32)
def voronoi(r,n,warp=0,wn=None,jit=.85):
    px,py=[(.5+(r.random((n,n))-.5)*jit).astype(np.float32) for _ in range(2)]; idv=r.random((n,n)).astype(np.float32)
    g=np.arange(S,dtype=np.float32)*n/S; X,Y=np.meshgrid(g,g)
    if warp: X=X+warp*wn[0]; Y=Y+warp*wn[1]
    ix,iy=np.floor(X).astype(np.int32),np.floor(Y).astype(np.int32); fx,fy=X-ix,Y-iy
    f1=np.full((S,S),9,np.float32); f2=f1.copy(); ID=np.zeros((S,S),np.float32)
    for dy in (-1,0,1):
        for dx in (-1,0,1):
            a,b=(iy+dy)%n,(ix+dx)%n; d=np.hypot(dx+px[a,b]-fx,dy+py[a,b]-fy); c=d<f1; f2=np.where(c,f1,np.minimum(f2,d)); ID=np.where(c,idv[a,b],ID); f1=np.where(c,d,f1)
    return f1,f2,ID
def sst(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def save(name,h,col,rough,rms):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1)); dy=(np.roll(h,-1,0)-np.roll(h,1,0)); k=rms/np.sqrt((dx**2+dy**2).mean()); dx,dy=np.clip(dx*k,-2.5,2.5),np.clip(dy*k,-2.5,2.5); l=1/np.sqrt(dx*dx+dy*dy+1)
    png(f'tex/{name}_n.png',np.stack([-dx*l*.5+.5,-dy*l*.5+.5,l*.5+.5],-1)); png(f'tex/{name}_m.png',np.stack([col,rough,norm(h)],-1)); return name
def grain(r,n):
    w=(noise(r,n*.25,n*.7),noise(r,n*.25,n*.7)); f1,f2,ID=voronoi(r,n,.16,w); g=sst(-.05,.48,f2-f1+.05*noise(r,n*.6,n*1.5)); fine=noise(r,300,800); low=norm(noise(r,1,6))
    return g*(.75+.25*ID)-.18*f1+.03*fine,g,ID,low,fine
def leather():
    r=np.random.default_rng(1); h,g,ID,low,fine=grain(r,60); f1,f2,_=voronoi(r,17,.25,(noise(r,4,14),noise(r,4,14))); crease=1-sst(.0,.06,f2-f1)
    pores=voronoi(r,110)[0]; h=h-.35*crease*norm(noise(r,2,9))-.12*(pores<.13)
    return save('leather',h,.80+.13*g+.05*ID+.05*(low-.5),.5+.16*(1-g)-.10*(low-.5)*2+.02*fine,.26)
def plastic():
    r=np.random.default_rng(2); low=norm(noise(r,1,6)); g=sst(-1.0,1.1,noise(r,55,105)+.35*noise(r,110,190)); fine=noise(r,300,800); return save('plastic',g+.03*fine,.87+.10*g+.05*(low-.5),.5+.14*(1-g)+.08*(low-.5),.17)
def perf():
    r=np.random.default_rng(3); h,g,ID,low,fine=grain(r,60); n=12; q=np.arange(S)*n/S; X,Y=np.meshgrid(q,q); X=X+.5*(np.floor(Y)%2); d=np.hypot(X%1-.5,Y%1-.5); hole=1-sst(.135,.185,d); rim=np.exp(-((d-.21)/.05)**2)
    return save('perf',h*(1-hole)*.5-2.0*hole+.12*rim,(.82+.12*g+.05*(low-.5))*(1-.88*hole),np.clip(.5+.15*(1-g)+.4*hole-.1*(low-.5),0,1),.34)
def grille():
    n=16; q=np.arange(S)*n/S; X,Y=np.meshgrid(q,q); X=X+.5*(np.floor(Y)%2); d=np.hypot(X%1-.5,Y%1-.5); hole=1-sst(.27,.34,d); return save('grille',-hole,1-.95*hole,.45+.5*hole,.5)
def carpet():
    r=np.random.default_rng(5); a=noise(r,30,420,0,(1,.35)); b=noise(r,30,420,0,(.35,1)); m=sst(-.4,.4,noise(r,20,60)); h=a*m+b*(1-m)+.5*noise(r,60,140); f1,f2,ID=voronoi(r,70); h=h*.4+.9*(1-f1); fl=noise(r,200,700)
    return save('carpet',h,np.clip(.62+.30*norm(h)+.10*ID+.25*(fl>3.0),0,1),.9+.05*ID,.75)
def fabric():
    r=np.random.default_rng(6); n=56; q=np.arange(S)*n/S*2*np.pi; X,Y=np.meshgrid(q,q); w=.35*noise(r,8,40); k=np.sin(X+w)*np.cos(Y*.5+w)+.7*np.abs(np.sin(Y+X*.5+w)); fz=noise(r,200,700); return save('fabric',k+.25*fz,.66+.32*norm(k)+.02*fz,.92+0*k,.35)
def brushed():
    r=np.random.default_rng(7); a=noise(r,20,900,0,(1,45)); return save('brushed',a,.93+.03*a,.5+.09*a,.09)
def smudge():       # gloss black: finger smears, dust, hairline scratches
    r=np.random.default_rng(8); base=norm(noise(r,1,10,.5)); sm=np.zeros((S,S),np.float32); yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
    for _ in range(26):
        cx,cy=r.random(2)*S; a=r.random()*np.pi; L,W=r.uniform(60,260),r.uniform(28,60); dx=(xx-cx+S/2)%S-S/2; dy=(yy-cy+S/2)%S-S/2; u=dx*np.cos(a)+dy*np.sin(a); v=-dx*np.sin(a)+dy*np.cos(a); e=np.exp(-(u/L)**4-(v/W)**4)
        sm=np.maximum(sm,e*r.uniform(.3,1)*(.65+.35*np.sin(v*.55+2*np.sin(u*.02))))
    dust=(noise(r,250,900)>3.55).astype(np.float32); scr=np.zeros((S,S),np.float32)
    for _ in range(14):
        x,y=r.random(2)*S; a=r.random()*np.pi*2; n=int(r.uniform(60,420)); t=np.arange(n); scr[(y+np.sin(a)*t).astype(int)%S,(x+np.cos(a)*t+3*np.sin(t/80)).astype(int)%S]=r.uniform(.3,1)
    return save('smudge',-.6*scr+.7*dust+.02*noise(r,2,8),np.clip(.35+.65*dust,0,1),np.clip(.10+.12*base+.55*sm*norm(noise(r,3,40))+.7*dust+.10*scr,0,1),.006)
def wrinkle():      # broad creases for seats and the gear boot
    r=np.random.default_rng(9); a=noise(r,2,9,.8,(1,.45)); b=noise(r,3,16,.8,(.6,1)); h=-np.abs(a)**.8-.45*np.abs(b)**.8+.25*noise(r,1,4); return save('wrinkle',h,.5+0*h,.5+0*h,.05)
def quilt():        # padded diamonds that line up with the stitched lines on the mats
    q=np.arange(S)/S*np.pi; X,Y=np.meshgrid(q,q); h=(np.abs(np.sin(X+Y))*np.abs(np.sin(X-Y)))**.45; return save('quilt',h,.5+0*h,.5+0*h,.42)
def asphalt():
    r=np.random.default_rng(21); f1,f2,ID=voronoi(r,190); st=np.clip(1-f1*1.25,0,1)*(.35+.65*ID); a,b,_=voronoi(r,5,.35,(noise(r,2,9),noise(r,2,9))); gate=sst(.55,.75,norm(noise(r,1,4))); crack=(1-sst(.0,.012,b-a))*gate; low=norm(noise(r,1,7,.4))
    return save('asphalt',st-1.6*crack+.1*noise(r,20,80),np.clip((.42+.45*ID*(st>.3)+.25*(low-.5))*(1-.6*crack),0,1),np.clip(.62+.2*(1-st)-.2*(low-.5),0,1),.5)
def plaster():
    r=np.random.default_rng(22); streak=norm(noise(r,6,70,.5,(9,1))); low=norm(noise(r,1,8,.5)); spot=norm(noise(r,40,300)); h=.5*noise(r,8,40)+.25*noise(r,80,400)
    return save('plaster',h,np.clip(.98-.34*sst(.48,.85,streak)-.20*(low-.35)-.06*spot,0,1),.8+0*h,.10)
def bark():
    r=np.random.default_rng(23); w=.5*noise(r,3,14); q=np.arange(S)/S*2*np.pi*13; X,Y=np.meshgrid(q,q); h=np.abs(np.sin(X/2+w*2.2))**.6+.35*noise(r,10,90,0,(4,1)); return save('bark',h,.45+.5*norm(h),.9+0*h,.6)
def pavers():
    r=np.random.default_rng(24); n=8; q=np.arange(S)*n/S; X,Y=np.meshgrid(q,q); X=X+.5*(np.floor(Y)%2); ID=r.random((n,n))[np.floor(Y).astype(int)%n,np.floor(X).astype(int)%n]; e=np.minimum(np.minimum(X%1,1-X%1),np.minimum(Y%1,1-Y%1)); j=sst(.012,.035,e); g=noise(r,80,500); return save('pavers',j+.02*g,(.55+.35*ID+.03*g+.1*(norm(noise(r,1,8))-.5))*(.4+.6*j),.75+0*g,.12)
ALL=dict(leather=leather,plastic=plastic,perf=perf,grille=grille,carpet=carpet,fabric=fabric,brushed=brushed,smudge=smudge,wrinkle=wrinkle,quilt=quilt,asphalt=asphalt,plaster=plaster,bark=bark,pavers=pavers)
if __name__=='__main__':
    os.makedirs('tex',exist_ok=True); want=sys.argv[1:] or list(ALL)
    with ProcessPoolExecutor(4) as ex:
        for f in [ex.submit(ALL[n]) for n in want]: print(f.result(),end=' ',flush=True)
    print()
