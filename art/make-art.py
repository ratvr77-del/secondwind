# Draws the wallpaper and the boot menu background. python3 art/make-art.py <rootfs>
import numpy as np, sys
from PIL import Image, ImageFilter
R=sys.argv[1]; W,H=2560,1440; rng=np.random.default_rng(17)
def lerp(stops,t):
    xs=[s[0] for s in stops]; return np.stack([np.interp(t,xs,[s[1][i] for s in stops]) for i in range(3)],-1)
yy=np.linspace(0,1,H)[:,None].repeat(W,1); xx=np.linspace(0,1,W)[None].repeat(H,0)
im=lerp([(0,(13,43,74)),(.28,(28,104,124)),(.5,(240,170,120)),(.62,(255,214,160)),(1,(255,214,160))],yy)
d=np.hypot((xx-.68)*W/H,yy-.46)
im+=np.exp(-d*5.5)[...,None]*np.array([95,72,30]); s=np.clip((.052-d)*H/2,0,1)[...,None]; im=im*(1-s)+np.array([255,246,220])*s
def ridge(base,amp,scale,rough):
    x=np.arange(W)/W; y=np.zeros(W)
    for o in range(8):
        f=scale*2**o; p=rng.random(f+2); i=(x*f).astype(int); t=x*f-i
        if o<3: t=t*t*(3-2*t)
        y+=(p[i]*(1-t)+p[i+1]*t)*rough**o
    y=(y-y.min())/(y.max()-y.min()); return (base-amp*y)*H
layers=[(.64,.17,3,.52,(205,150,132)),(.70,.17,4,.5,(140,122,130)),(.77,.15,3,.47,(66,100,116)),(.86,.15,4,.44,(27,72,90)),(.97,.15,3,.40,(9,38,54))]
for i,(b,a,sc,r,c) in enumerate(layers):
    depth=np.arange(H)[:,None]-ridge(b,a,sc,r)[None]; m=np.clip(depth+.5,0,1)[...,None]
    haze=np.exp(-np.maximum(depth,0)/170)[...,None]; mist=np.array([250,200,155]) if i<3 else np.array([44,104,118])
    k=.45 if i<3 else .22; col=np.array(c)*(1-k*(1-haze))+(1-haze)*mist*k; im=im*(1-m)+col*m
im+=rng.normal(0,1.3,(H,W,1)); im=Image.fromarray(np.clip(im,0,255).astype('u1'))
im.save(R+'/usr/share/backgrounds/secondwind.jpg',quality=93)
L=np.asarray(im)@np.array([.3,.59,.11])/255   # two more moods from the same drawing
def tone(name,stops): Image.fromarray(np.clip(lerp(stops,L)+rng.normal(0,1.2,(H,W,1)),0,255).astype('u1')).save(f'{R}/usr/share/backgrounds/{name}.jpg',quality=93)
tone('secondwind-night',[(0,(5,8,22)),(.3,(20,30,66)),(.6,(62,66,128)),(.85,(148,128,190)),(1,(240,236,255))])
tone('secondwind-rose',[(0,(38,14,40)),(.3,(108,38,84)),(.6,(222,110,120)),(.85,(255,190,170)),(1,(255,246,232))])
tone('secondwind-forest',[(0,(6,20,14)),(.3,(22,66,46)),(.6,(92,138,84)),(.85,(206,214,140)),(1,(255,250,220))])
tone('secondwind-ocean',[(0,(4,18,38)),(.3,(8,62,104)),(.6,(40,142,176)),(.85,(150,220,220)),(1,(244,255,250))])
g=im.resize((1366,768),Image.LANCZOS).crop((171,0,1195,768)).filter(ImageFilter.GaussianBlur(14)); Image.blend(g,Image.new('RGB',g.size,(6,24,36)),.62).save('art/grub.png')
