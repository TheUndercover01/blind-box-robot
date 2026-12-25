"""Sound for one video: a quiet bed, a motor hum that follows the real joint speeds, and knocks at the moments the real objects hit the box or each other. The test itself has no sound."""
import numpy as np
from scipy.io import wavfile
SR=48000
def make(shots,path,fps=30):
    from scene3d import Track,clock
    rng=np.random.default_rng(3); N=sum(s['n'] for s in shots); T=np.arange(int(N/fps*SR))/SR; out=np.zeros(len(T))
    def add(t,x,g=1.):
        i=int(t*SR)
        if 0<=i<len(out): x=x[:len(out)-i]; out[i:i+len(x)]+=g*x
    def knock(hz,d,br):
        t=np.arange(int(.5*SR))/SR; return np.exp(-t/d)*(np.sin(2*np.pi*hz*t)+.5*np.sin(2*np.pi*hz*2.76*t)*np.exp(-t/(d*.4)))*.5+br*.25*np.exp(-t/.007)*rng.normal(size=len(t))
    def boom(): t=np.arange(int(1.6*SR))/SR; return np.exp(-t/.45)*np.sin(2*np.pi*(48*t+2.16*(1-np.exp(-t/.12))))
    def swish(): n=int(.7*SR); u=np.linspace(0,1,n); x=np.convolve(rng.normal(size=n+63),np.hanning(64)/32,'valid')[:n]; return np.sin(np.pi*u)**2*x
    out+=.07*sum(a*np.sin(2*np.pi*h*T+p) for h,a,p in((55,.5,0),(55.3,.5,1),(82.5,.28,2),(110.2,.16,.5)))*(.75+.25*np.sin(2*np.pi*T/7))
    VOICE=[(1150,.10,.8),(2100,.16,.5),(420,.06,1.)]; f0=0   # wrench, steel ball, toy car
    for s in shots:
        real=[l for l in s['layers'] if l['show']=='real']; share=1/max(len(real),1)**.5; add(f0/fps,boom(),.35)
        for l in real:
            tr=Track(l['run'],'real'); jv=np.load(__import__('os').path.join(__import__('os').path.dirname(__file__),'data/motion.npz'))[l['run']+'/real/jv']; F=np.arange(0,s['n']+1/8,1/8); tt=np.array([clock(l['t'],f) for f in F]); rate=np.clip(np.gradient(tt)*8*fps,0,3); v=np.interp(tt*100,np.arange(len(jv)),jv)*rate
            a,b=int(f0/fps*SR),min(int((f0+s['n'])/fps*SR),len(out)); x=np.interp(np.arange(b-a)/SR*fps,F,v); ph=2*np.pi*np.cumsum(70+40*np.minimum(x,4))/SR; fade=np.minimum(1,np.minimum(np.arange(b-a),np.arange(b-a)[::-1])/(.04*SR)); out[a:b]+=share*fade*.045*np.minimum(x,2.5)*(np.sin(ph)+.5*np.sin(2.01*ph)+.25*np.sin(5.03*ph))
            C,Q=tr.crate[:,:3],tr.crate[:,3:]; qv=-Q[:,1:]; qw=Q[:,:1]
            for body,(hz,d,br) in enumerate(VOICE):
                r=tr.obj[:,body,:3]-C; u=np.cross(qv,r); r=r+2*(qw*u+np.cross(qv,u)); hit=np.linalg.norm(np.diff(np.gradient(r,.01,axis=0),axis=0),axis=1); last=-9
                for u0,u1,q0,q1 in [(p[2],p[3],p[0],p[1]) for p in l['t'] if p[3]-p[2]>.2]:
                    i0,i1=int(u0*100),min(int(u1*100),len(hit)); pk=[i for i in range(i0+1,i1-1) if hit[i]>.13 and hit[i]>=hit[max(i-6,0):i+7].max()]
                    for i in pk: add((f0+q0+(i/100-u0)/(u1-u0)*(q1-q0))/fps,knock(hz,d,br),share*min(hit[i],.9)*.6)
        for l in s['layers']:
            if isinstance(l['show'],list): [add((f0+f)/fps,swish(),.12) for f,_ in l['show'][1:]]
            for f,v in l.get('scan',[])[1:]: add((f0+f-34)/fps,swish(),.3); add((f0+f)/fps,boom(),.5)
            if l['show']=='chart':
                import charts as K
                if l['kind']=='tests': [add((f0+8+i*9)/fps,swish(),.12) for i in range(4)]
                else: add((f0+8)/fps,swish(),.3); [add((f0+79+n*14+i*4)/fps,knock(620+90*n,.09,.3),.4) for i in range(4) for n in range(K.NAMED[i])]
        if s.get('dots'):
            import charts as K; from make import dot
            for r,row in enumerate((K.REAL,)+K.SAID):
                for b,n in enumerate(row): add((f0+dot(s['dots'],r,b,0))/fps,knock(520+70*r,.05,.2),.22 if r else .4)
        for w in s['words']:
            if w['cross']: add((f0+w['cross'])/fps,knock(150,.12,.4),.5)
        f0+=s['n']
    out*=np.clip(np.minimum(T/.03,(T[-1]-T)/.5),0,1); out=np.tanh(out*1.3); out/=np.abs(out).max()/.72; L=out+.12*np.roll(out,int(.011*SR)); R=out+.12*np.roll(out,int(.017*SR)); wavfile.write(path,SR,(np.stack([L,R],1)/1.13*32767).astype(np.int16))
