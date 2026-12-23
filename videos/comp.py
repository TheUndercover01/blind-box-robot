"""comp.py VIDEO  -> background frames + overlay, with a soft vignette. comp.py VIDEO test: contact sheet from preview frames"""
import sys,os,glob; from PIL import Image
SEQ=dict(hook2=[('h1',96),('n2',84),('ab',57),('bb',57),('cb',57),('db',57),('n6',66),('h4',90)],hero=[('h1',96),('h2',96),('h3',105),('h4',120)],car=[('c1',75),('c2',80),('c3',80),('c4',95)],think=[('t1',96),('t2',230)],trio=[('u1',52),('w1',76),('u2',56),('w2',90),('u3',52),('w3',90)],all=[('all',210)],miss=[('g1',90),('g2',250)])
def src(v,f):
    for s,n in SEQ[v]:
        if f<n: return s,f
        f-=n
import numpy as np
_y,_x=np.mgrid[0:1350,0:1080]; _r=np.hypot((_x-600)/900.,(_y-520)/820.); GR=(np.clip(1-_r,0,1)**1.3)[...,None]*np.array([15,23,42.])   # faint blue haze behind the subject
def haze(im):
    a=np.asarray(im,np.float32); a=255-(255-a)*(1-GR/255); return Image.fromarray(np.clip(a+np.random.default_rng(1).uniform(-.5,.5,a.shape),0,255).round().astype('uint8'))
MV=[('i',205),('sp',616),('e',75)]
def mvbg(f,pre):
    for s,n in MV:
        if f<n: break
        f-=n
    def g(s,i):
        p=f'mv/{s}/{i:04d}.png'
        if pre and not os.path.exists(p): p=f'mvp/{s}/{i-i%2:04d}.png'
        return Image.open(p).convert('RGB')
    if s!='sp': return haze(g(s,f).resize((1080,1350),Image.LANCZOS))
    # the full-screen shot shrinks into the top half while Claude's half slides up from below
    e=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1)); u=e(f/20); h=round(1350-675*u); S=Image.new('RGB',(1080,1350))
    def cover(im,h):
        k=max(1080/im.width,h/im.height); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS); x,y=(im.width-1080)//2,(im.height-h)//2; return im.crop((x,y,x+1080,y+h))
    T=cover(g('r',f) if f<481 else g('f',f-481),h)
    if f<16: T=Image.blend(cover(g('i',204),h),T,e((f-3)/12))
    S.paste(T,(0,0)); S=haze(S); B=Image.new('RGB',(1080,675)); B.paste(g('s',f).resize((828,518),Image.LANCZOS),(180,26)); b=np.asarray(B,np.float32); w=np.clip(1-np.hypot((_x[:675]-590)/950.,(_y[:675]-290)/560.),0,1)[...,None]*np.array([74,30,14.])+np.array([20,9,6.])
    S.paste(Image.fromarray(np.clip(255-(255-b)*(1-w/255)+np.random.default_rng(1).uniform(-.5,.5,b.shape),0,255).round().astype('uint8')),(0,h)); return S
def warmbg(h): 
    y,x=np.mgrid[0:h,0:1080]; return np.clip(1-np.hypot((x-(540 if h>900 else 420))/950.,(y-(675 if h>900 else 290))/(900. if h>900 else 560.)),0,1)[...,None]*np.array([80,32,15.])+np.array([20,9,6.])
WB={}
def warm(im):
    h=im.height; w=WB.setdefault(h,warmbg(h)); b=np.asarray(im,np.float32); return Image.fromarray(np.clip(255-(255-b)*(1-w/255)+np.random.default_rng(1).uniform(-.5,.5,b.shape),0,255).round().astype('uint8'))
def warm2(im,u):
    w=warmbg(1350)*(1-u); w[:675]+=warmbg(675)*u; w[675:]+=warmbg(675)[-1]*u; b=np.asarray(im,np.float32); return Image.fromarray(np.clip(255-(255-b)*(1-w/255)+np.random.default_rng(1).uniform(-.5,.5,b.shape),0,255).round().astype('uint8'))
def toolsbg(f,pre):
    def g(s,i,sz):
        p=f'mv2/{s}/{i:04d}.png'
        if pre and not os.path.exists(p): p=f'mv2p/{s}/{i-i%2:04d}.png'
        return Image.open(p).convert('RGB').resize(sz,Image.LANCZOS)
    e=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1)); F=(1080,1350)
    if f<275: return haze(g('a',f,F))
    if f<365:
        i=f-275; b=warm(g('c',i,F)); return b if i>=10 else Image.blend(haze(g('a',274,F)),b,e((i+1)/10))
    if f<740:
        i=f-365; u=e(i/18); Y=round(675*u); S=Image.new('RGB',F); B=Image.new('RGB',(1080,675)); k=round(211*e((i-314)/30)); B.paste(g('b',i,(670,419)),(k,45)); B=warm(B)
        if i<20:
            z=1-.575*u; im=g('c',89,F).resize((round(1080*z),round(1350*z)),Image.LANCZOS); R_=np.asarray(im,np.float32); cx,cy=540+(355-540)*u,650+(245-650)*u; H=1350-Y; big=Image.new('RGB',(1080,1350)); big.paste(im,(round(cx-540*z),round(cy-650*z))); q=Image.new('RGB',(1080,1350)); w=e((i-11)/8)
            P0=Image.new('RGB',(1080,675)); P0.paste(g('b',i,(670,419)),(0,45)); q.paste(P0,(0,0)); big=Image.blend(big,q,w); S.paste(warm2(big,u),(0,Y))
        else: S.paste(B,(0,675))
        if Y>0: T=Image.new('RGB',F); T.paste(g('t',i,(1080,675)),(0,0)); S.paste(haze(T).crop((0,675-Y,1080,675)),(0,0))
        return S
    i=f-740; b=haze(g('z',i,F)); return b if i>=10 else Image.blend(toolsbg(739,pre),b,e((i+1)/10))
def bg(v,f,pre):
    if v=='tools': return toolsbg(f,pre)
    if v=='movie': return mvbg(f,pre)
    s,i=src(v,f)
    if s in('ab','bb','cb','db'):
        S=Image.new('RGB',(1080,1350))
        for j,q in enumerate('pq'):
            p=f'frames/{q}{s[0]}/{i:04d}.png'
            if pre and not os.path.exists(p): c=sorted(glob.glob(f'prev/{q}{s[0]}/*.png')); p=min(c,key=lambda x:abs(int(x[-8:-4])-i))
            S.paste(Image.open(p).convert('RGB').resize((1080,675),Image.LANCZOS),(0,675*j))
        return haze(S)
    p=f'frames/{s}/{i:04d}.png'
    if pre and not os.path.exists(p): c=sorted(glob.glob(f'prev/{s}/*.png')); p=min(c,key=lambda x:abs(int(x[-8:-4])-i))
    return haze(Image.open(p).convert('RGB').resize((1080,1350),Image.LANCZOS))
if __name__=='__main__':
    v=sys.argv[1]; F=[int(x) for x in sys.argv[2].split(',')]; os.system(f'rm -rf ovt/{v}'); S=Image.new('RGB',(360*len(F),450))
    for k,f in enumerate(F):
        os.system(f'node ov.js {v} {f} {f+1} 1 ovt/{v}'); b=bg(v,f,True); o=Image.open(f'ovt/{v}/{f:04d}.png'); b.paste(o,(0,0),o); S.paste(b.resize((360,450),Image.LANCZOS),(360*k,0))
    S.save(f'ct_{v}.png')
