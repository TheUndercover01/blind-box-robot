"""widescreen layers: full-screen shots, or real box on the left and the model's copy on the right. compw.py VIDEO a:b [test]"""
import sys,os,numpy as np; from PIL import Image
e=lambda x:(lambda x:x*x*(3-2*x))(min(max(x,0),1)); L=Image.LANCZOS; F=(1920,1080); H=(960,1080)
def glow(w,cx,cy,rx,ry,c,p=1.): y,x=np.mgrid[0:1080,0:w]; return ((np.clip(1-np.hypot((x-cx)/rx,(y-cy)/ry),0,1)**p)[...,None]*np.array(c)).astype(np.float32)
NZ=np.random.default_rng(1).uniform(-.5,.5,(1080,1920,1)).astype(np.float32)
W={('h',1920):glow(1920,1200,430,1150,760,(15,23,42.),1.3),('h',960):glow(960,480,430,800,760,(15,23,42.),1.3)}
WP=glow(960,480,420,760,760,(80,32,15.))+np.array([20,9,6.],np.float32); WF=glow(1920,1200,520,1300,900,(80,32,15.))+np.array([20,9,6.],np.float32)
def scr(im,w): a=np.asarray(im,np.float32); return Image.fromarray(np.clip(255-(255-a)*(1-w/255)+NZ[:,:a.shape[1]],0,255).round().astype('uint8'))
haze=lambda im:scr(im,W['h',im.width])
def get(d,s,i,sz,pre):
    p=f'{d}/{s}/{i:04d}.png'
    if pre and not os.path.exists(p): import glob; p=min(glob.glob(f'{d}/{s}/*[0-9].png'),key=lambda q:abs(int(q[-8:-4])-i))
    return Image.open(p).convert('RGB').resize(sz,L)
def movie(f,pre):
    g=lambda s,i,z:get('mvw',s,i,z,pre)
    if f<205: return haze(g('i',f,F))
    if f>=821:
        i=f-821; b=haze(g('e',i,F)); return b if i>=8 else Image.blend(movie(820,pre),b,e((i+1)/8))
    i=f-205; X=1920-round(960*e(i/20)); S=Image.new('RGB',F); T=haze(g('r',i,H) if i<481 else g('f',i-481,H)); R=scr(g('s',i,H),WP)
    if i<20:
        u=e(i/20); q=round(238*u); A=haze(g('i',204,F)); A=A.crop((q,0,q+X,1080)) if q+X<=1920 else A.crop((1920-X,0,1920,1080)); B=Image.new('RGB',(X,1080)); B.paste(T,((X-960)//2,0)); S.paste(Image.blend(A,B,e((i-6)/13)),(0,0))
    else: S.paste(T,(0,0))
    S.paste(R,(X,0)); return S
def tools(f,pre):
    g=lambda s,i,z:get('mv2w',s,i,z,pre)
    if f<275: return haze(g('a',f,F))
    if f<365:
        i=f-275; b=scr(g('c',i,F),WF); return b if i>=10 else Image.blend(haze(g('a',274,F)),b,e((i+1)/10))
    if f<740:
        i=f-365; X=round(960*e(i/18)); S=Image.new('RGB',F); S.paste(scr(g('b',i,H),WP),(960,0))
        if i<20:
            u=e(i/18); c=g('c',89,F); M=Image.new('RGB',F); M.paste(c,(round(48*u),round(-108*u))); w=WF*(1-u); w[:,960:]+=WP*u; w[:,:960]+=WP[:,:1]*u; S.paste(Image.blend(scr(M,w),S,e((i-10)/9)),(0,0)) if i<19 else None
        if X>0: S.paste(haze(g('t',i,H)).crop((960-X,0,960,1080)),(0,0))
        return S
    i=f-740; b=haze(g('z',i,F)); return b if i>=10 else Image.blend(tools(739,pre),b,e((i+1)/10))
if __name__=='__main__':
    v=sys.argv[1]; pre=len(sys.argv)>3; a=sys.argv[2]; R=[int(x) for x in a.split(',')] if ',' in a else range(*map(int,a.split(':')))
    os.makedirs(f'cpw/{v}',exist_ok=True)
    for i in R: b=dict(movie=movie,tools=tools)[v](i,pre).resize((2560,1440),L); o=Image.open(f'ovw/{v}/{i:04d}.png').convert('RGBA'); b.paste(o,(0,0),o); b.save(f'cpw/{v}/{i:04d}.png',compress_level=1)
