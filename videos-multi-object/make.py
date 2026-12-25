"""Makes the videos.
  python make.py 1                    one full-quality video (1, 2 or all)
  python make.py all --quality draft  small and quick, to check timing first
  python make.py 1 --words            redraw only the words and sound, keeping finished 3D pictures
  python make.py 1 --stills 12        12 stills on one sheet, no video
Stop at any time and run the same command again: finished pictures are kept."""
import argparse,os,sys,subprocess,json,time,hashlib
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
Q=dict(tiny=dict(size=320,samples=4,noise=.2,melt=.003),draft=dict(size=640,samples=16,noise=.1,melt=.002),good=dict(size=1920,samples=64,noise=.03,melt=.0011),best=dict(size=2560,samples=160,noise=.015,melt=.0009))
FPS=30
def px(v,n): return int(round(v*n/2))*2
def rect(l,W,H): x,w=l['at']; y,h=l.get('row',(0,1)); return px(x,W),px(y,H),px(w,W),px(h,H)
def folder(v,s,l,q,name):
    """Pictures live in a folder named after their settings, so an edited shot is drawn again and an unedited one is not"""
    k=hashlib.md5(json.dumps([l,s['n'],Q[q]],sort_keys=True).encode()).hexdigest()[:8]; return os.path.join(HERE,'work',f'{name}-{q}',f"{s['id']}-{l['id']}-{k}")
def frames(s,step,off=0): return [f for f in range(s['n']) if (f+off)%step==0]
# ---------- words ----------
FONT={}
def font(b,z):
    from PIL import ImageFont
    if (b,z) not in FONT: FONT[b,z]=ImageFont.truetype(os.path.join(HERE,'fonts',f'InterDisplay-{b}.otf'),z)
    return FONT[b,z]
def wrap(t,f,width):
    L=['']
    for w in t.split(' '):
        n=(L[-1]+' '+w).strip()
        if L[-1] and f.getlength(n)>width: L.append(w)
        else: L[-1]=n
    return L
def write(img,w,f,k):
    """Draw one piece of text on frame f; k scales the 2560 x 1440 layout to this size"""
    from PIL import Image,ImageDraw,ImageFilter
    if not w['text'] or not w['a']<=f<w['b']: return
    e=min((f-w['a']+1)/9,1); out=min((w['b']-f)/7,1); al=(1-(1-e)**3)*out; dy=(1-e)**3*26
    F=font(w['bold'],max(int(round(w['size']*k)),6)); L=wrap(w['text'],F,w['width']*k); lh=w['size']*k*1.14; left=len(w['text']) if not w['type'] else int((f-w['a'])*1.9)
    box=[]; y=(w['y']+dy)*k
    for t in L: n=F.getlength(t); x=w['x']*k-(n if w['align']=='right' else n/2 if w['align']=='centre' else 0); box.append((x,y,t,n)); y+=lh
    if w['cross'] and f>=w['cross']: x,yy,t,n=box[-1]; z=min((f-w['cross']+1)/5,1); r=w['size']*k*.27*(1.5-.5*z); cx,cy=x+n+w['size']*k*.62,yy+w['size']*k*.64
    lay=Image.new('L',img.size,0); d=ImageDraw.Draw(lay)
    for x,yy,t,n in box:
        s=t[:max(left,0)]; left-=len(t)+1
        if s: d.text((x,yy),s,font=F,fill=255)
    bb=lay.getbbox()
    if not bb: return
    g=int(w['size']*k*.25)+4; bb=(max(bb[0]-g,0),max(bb[1]-g,0),min(bb[2]+g,img.width),min(bb[3]+g,img.height)); c=lay.crop(bb); sh=c.filter(ImageFilter.GaussianBlur(w['size']*k*.09+1)).point(lambda v:int(min(v*1.3,255)*.75*al)); img.paste((0,0,0),bb[:2],sh) if 0 else img.paste(Image.new('RGB',c.size,(0,0,0)),bb[:2],sh)
    img.paste(Image.new('RGB',c.size,tuple(w['color'])),bb[:2],c.point(lambda v:int(v*al)))
    if w['cross'] and f>=w['cross']:
        m=Image.new('L',(img.width*2,img.height*2),0); q=ImageDraw.Draw(m); cx*=2; cy*=2; r*=2; lw=max(int(w['size']*k*.24),2)
        for a in(-1,1): q.line([(cx-r,cy-a*r),(cx+r,cy+a*r)],fill=int(255*out),width=lw)
        img.paste(Image.new('RGB',img.size,(255,90,79)),(0,0),m.resize(img.size,Image.LANCZOS))
# ---------- putting one frame together ----------
BG={}
def backdrop(w,h,tint):
    import numpy as np; from PIL import Image
    if (w,h,tint) not in BG:
        y,x=np.mgrid[0:h,0:w]; r=np.clip(np.hypot((x/w-.5)*1.15,(y/h-.45)*1.0)/.62,0,1)[...,None]; c=((74,29,12),(22,9,5)) if tint=='orange' else ((4,48,84),(3,13,26)); a=np.array(c[0],float)*(1-r)+np.array(c[1],float)*r; a+=np.random.default_rng(0).normal(0,.7,a.shape); BG[w,h,tint]=Image.fromarray(np.clip(a,0,255).astype('uint8'))
    return BG[w,h,tint].copy()
def picture(s,f,dirs,W,H):
    from PIL import Image,ImageDraw
    k=W/2560; img=Image.new('RGB',(W,H),(3,4,7)); d=ImageDraw.Draw(img)
    for l,dr in zip(s['layers'],dirs):
        x,y,w,h=rect(l,W,H); p=Image.open(f'{dr}/{f:04d}.png')
        if isinstance(l['show'],list):
            b=backdrop(w,h,l.get('tint','orange')); p=p.convert('RGBA'); b.paste(p,(0,0),p); p=b
            if s.get('slide'): e=1-min((f+1)/14,1); x+=int(w*e**3)
        img.paste(p.convert('RGB'),(x,y))
        if isinstance(l['show'],list) and not l.get('row'): d.rectangle([x-int(3*k),0,x+int(3*k),H],fill=(255,138,92))
    for l in s['layers']: # dark gaps between small panes
        if l.get('row'): x,y,w,h=rect(l,W,H); d.rectangle([x,y,x+w-1,y+h-1],outline=(3,4,7),width=max(int(4*k),1))
    if s.get('dots'): dots(img,s['dots'],f,k)
    for l in s['layers']:
        if l['show']=='chart': numbers(img,s,l,f,k)
    if s.get('graph') or any(w['type'] for w in s['words']): # darker band behind the notes
        import numpy as np; a=np.clip((np.arange(H)/H-.66)/.12,0,1)*225; m=Image.fromarray(np.repeat(a.astype('uint8')[:,None],W,1)); img.paste(Image.new('RGB',(W,H),(4,5,9)),(0,0),m)
    for g in s.get('graph',[]): graph(img,s,g,f,k)
    for w in s['words']: write(img,w,f,k)
    return img
INK,ORANGE,BLUE,DIM=(255,255,255),(255,138,92),(122,180,248),(150,160,178)
def dots(img,D,f,k):
    """How many things each model said, one dot for each thing, box by box"""
    from PIL import Image,ImageDraw
    import charts as K; from videos import w; d=ImageDraw.Draw(img); x0,dx=1040,370
    for r,(nm,row,c) in enumerate(zip(('Really inside',)+K.NAMES,(K.REAL,)+K.SAID,(INK,ORANGE,ORANGE,BLUE,BLUE))):
        y=420+r*196+(44 if r else 0); write(img,w(nm,130,y-44,72,D['a']-8+r*3,bold='SemiBold'),f,k)
        for b,n in enumerate(row):
            for i in range(n):
                e=min(max((f-dot(D,r,b,i))/9,0),1); e=1+2.7*(e-1)**3+1.7*(e-1)**2 if e else 0
                if e<=.02: continue
                q=36*e; z=4; m=Image.new('L',(int(100*k*z),)*2,0); o=50*k*z; ImageDraw.Draw(m).ellipse([o-q*k*z,o-q*k*z,o+q*k*z,o+q*k*z],fill=255); m=m.resize((int(100*k),)*2,Image.LANCZOS); img.paste(c,(int((x0+b*dx+i*88-50)*k),int((y-50)*k)),m)
    for b in range(4): write(img,w(f'box {b+1}',x0-36+b*dx,262,54,D['a']-6+b*D['each'],color=DIM,bold='Medium'),f,k)
    if f>=D['a']: d.rectangle([130*k,540*k,(130+2300*min((f-D['a'])/16,1))*k,540*k+max(4*k-1,0)],fill=(52,58,74))
def dot(D,r,b,i): return D['a']+b*D['each']+(8+r*4 if r else 0)+i*3
def numbers(img,s,l,f,k):
    """Names under the bars and the count above them, following the 3D picture"""
    import charts as K; from videos import w; n=s['n']
    for i,nm in enumerate(K.NAMES):
        x,y=K.project((K.X[i],-.055,0),n,f); write(img,w(nm,x*2560,y*1440+34,62,-20,bold='SemiBold',align='centre'),f,k)
        if l['kind']=='tests': g=K.grown(i,f); v,top,a=round(K.TESTS[i]*g),K.bar(i)*g,8+i*9
        else: v,top,a=K.count(i,f),.02+9*K.STEP+K.SMALL,64
        x,y=K.project((K.X[i],0,top),n,f); write(img,w(str(v),x*2560,y*1440-172,120,a,align='centre'),f,k)
TQ={}
def graph(img,s,g,f,k):
    """Force at one joint, as the change against an empty box: the real reading in white, the guess in orange, drawn as the move plays"""
    if not g['a']<=f<g['b']: return
    import numpy as np; from PIL import Image,ImageDraw
    if not TQ: TQ['d']=np.load(os.path.join(HERE,'data','torque.npz')); TQ['m']=json.load(open(os.path.join(HERE,'data','scenes.json')))['runs']['opus56']['moves']
    A,B=[np.convolve(np.pad(TQ['d'][f"{n}/{g['move']}"][:,g['joint']-1],7,mode='edge'),np.ones(15)/15,'valid') for n in('real',g['guess'])]
    t=clk(s['layers'][0]['t'],f); a0,b0=TQ['m'][g['move']][1:3]; p=min(max((t-a0)/(b0-a0),0),1) if t>=a0-.01 else 0; n=max(int(p*len(A)),2)
    x0,x1,y0,y1=950,2490,1075,1385; lo,hi=min(A.min(),B.min()),max(A.max(),B.max()); z=2*k; al=min((f-g['a']+1)/8,(g['b']-f)/7,1)
    lay=Image.new('RGBA',(int((x1-x0+40)*z),int((y1-y0+40)*z)),(0,0,0,0)); d=ImageDraw.Draw(lay); X=lambda i:(20+(x1-x0)*i/(len(A)-1))*z; Y=lambda v:(20+(y1-y0)*(1-(v-lo)/(hi-lo)))*z
    d.line([X(0),Y(min(max(0,lo),hi)),X(len(A)-1),Y(min(max(0,lo),hi))],fill=(120,130,150,110),width=max(int(3*z),1))
    for V,c,wd in((B,(255,138,92,255),11),(A,(255,255,255,255),7)):
        P=[(X(i),Y(V[i])) for i in range(0,n,2)]
        if len(P)>1: d.line(P,fill=c,width=max(int(wd*z),1),joint='curve')
        r=wd*z*1.1; d.ellipse([P[-1][0]-r,P[-1][1]-r,P[-1][0]+r,P[-1][1]+r],fill=c)
    lay=lay.resize((lay.width//2,lay.height//2),Image.LANCZOS); img.paste(lay.convert('RGB'),(int((x0-20)*k),int((y0-20)*k)),lay.getchannel('A').point(lambda v:int(v*al)))
def clk(S,f):
    for a,b,u,v in S:
        if f<b: return u+(v-u)*min(max((f-a)/(b-a),0),1)
    return S[-1][3]
def blend(shots,dirs,i,f,W,H,cache):
    """Six-frame dissolve between shots"""
    from PIL import Image
    p=picture(shots[i],f,dirs[i],W,H)
    if i and f<6 and cache.get(i-1): p=Image.blend(cache[i-1],p,(f+1)/7)
    if f==shots[i]['n']-1: cache[i]=p
    return p
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('video',choices=['1','2','all']); a.add_argument('--quality',choices=list(Q),default='best'); a.add_argument('--device',default='auto',help='auto, optix, cuda, hip, metal, oneapi or cpu'); a.add_argument('--words',action='store_true'); a.add_argument('--stills',type=int,default=0); a.add_argument('--jobs',type=int,default=1,help='layers drawn at the same time'); a.add_argument('--layer',help=argparse.SUPPRESS); a.add_argument('--frames',help=argparse.SUPPRESS); o=a.parse_args()
    from videos import VIDEOS; q=Q[o.quality]; W=q['size']; H=W*9//16
    if o.layer:
        import scene3d; name,V=VIDEOS[o.video]; i,j=map(int,o.layer.split(',')); s=V[i]; l=dict(s['layers'][j],n=s['n']); _,_,w,h=rect(l,W,H); return scene3d.draw(l,w,h,q,o.device,folder(o.video,s,s['layers'][j],o.quality,name),[int(x) for x in o.frames.split(',')],q['melt'])
    for v in (VIDEOS if o.video=='all' else [o.video]):
        name,V=VIDEOS[v]; N=sum(s['n'] for s in V); print(f'Video {v}: {name}, {N/FPS:.1f} seconds, {N} frames',flush=True); dirs=[[folder(v,s,l,o.quality,name) for l in s['layers']] for s in V]; want=[]; pos=0
        pick=None
        if o.stills: g=[int((k+.5)*N/o.stills) for k in range(o.stills)]; pick=set(g)
        for i,s in enumerate(V): want.append([f for f in range(s['n']) if pick is None or pos+f in pick]); pos+=s['n']
        if not o.words:
            jobs=[]
            for i,s in enumerate(V):
                for j,l in enumerate(s['layers']):
                    todo=[f for f in want[i] if not os.path.exists(f'{dirs[i][j]}/{f:04d}.png')]
                    for c in range(0,len(todo),200): jobs.append((i,j,todo[c:c+200]))
            t0=time.time(); run=[]; done=0
            def start(x): print(f"  drawing {V[x[0]]['id']} / {V[x[0]]['layers'][x[1]]['id']}: {len(x[2])} pictures",flush=True); return subprocess.Popen([sys.executable,os.path.abspath(__file__),v,'--quality',o.quality,'--device',o.device,'--layer',f'{x[0]},{x[1]}','--frames',','.join(map(str,x[2]))])
            total=len(jobs)
            while jobs or run:
                while jobs and len(run)<o.jobs: run.append(start(jobs.pop(0)))
                time.sleep(.3)
                for p in run[:]:
                    if p.poll() is None: continue
                    run.remove(p); done+=1
                    if p.returncode:
                        for r in run: r.terminate()
                        sys.exit('Drawing stopped with an error (see above). Run the same command to carry on.')
                    print(f'  {done} of {total} parts done after {(time.time()-t0)/60:.1f} min',flush=True)
        miss=[f'{dirs[i][j]}/{f:04d}.png' for i,s in enumerate(V) for j in range(len(s['layers'])) for f in want[i] if not os.path.exists(f'{dirs[i][j]}/{f:04d}.png')]
        if miss: sys.exit(f'{len(miss)} pictures are missing, the first is {miss[0]}. Run without --words.')
        os.makedirs(HERE+'/out',exist_ok=True)
        if o.stills:
            from PIL import Image; T=[picture(s,f,dirs[i],W,H) for i,s in enumerate(V) for f in want[i]]; c=3; sh=Image.new('RGB',(W*c,H*-(-len(T)//c)))
            for n,p in enumerate(T): sh.paste(p,(n%c*W,n//c*H))
            fn=f'{HERE}/out/{name}-stills.png'; sh.save(fn); print('  saved',fn); continue
        import imageio_ffmpeg,sound; wav=f'{HERE}/work/{name}-{o.quality}.wav'; sound.make(V,wav,FPS); fn=f'{HERE}/out/{name}-{o.quality}.mp4'
        p=subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wav,'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf','15','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',fn],stdin=subprocess.PIPE); cache={}
        for i,s in enumerate(V):
            for f in range(s['n']): p.stdin.write(blend(V,dirs,i,f,W,H,cache).tobytes())
        p.stdin.close()
        if p.wait(): sys.exit('The video file could not be written.')
        print('  saved',fn,flush=True)
if __name__=='__main__': main()
