"""Hidden odd shapes, full search over families: does the right shape win, and how close is the 3D overlap?"""
import sys,json,time,math,numpy as np
from multiprocessing import Pool
import flip
from flip import *
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation as Ro
P=[["turn","roll",90.],["turn","pitch",90.],["turn","roll",-90.],["turn","pitch",-75.],["tilt","left",12.],["shake","pitch",2.,2.]]
W=[NOISE/np.sqrt({"turn":300,"tilt":200,"shake":200}[c[0]]/20) for c in P]
def rho(vs,M): return [M*v/sum(vs) for v in vs]
def geoms(f,p):
    if f=="box": a,b,c=p; return [("box",(a,b,c),(0,0,0),(0,0,0),1.)],c
    if f=="cyl": r,h=p; return [("cylinder",(r,h),(0,0,0),(0,0,0),1.)],h
    if f=="ball": r,=p; return [("sphere",(r,),(0,0,0),(0,0,0),1.)],r
    if f=="L": a,b,t=p; w=rho([a,b],1); g=[("box",(a,t,t),(0,0,0),(0,0,0),w[0]),("box",(t,b,t),(-a+t,b+t,0),(0,0,0),w[1])]
    if f=="T": a,b,t=p; w=rho([a,b],1); g=[("box",(a,t,t),(0,0,0),(0,0,0),w[0]),("box",(t,b,t),(0,b+t,0),(0,0,0),w[1])]
    if f=="dumb": r,s,d=p; w=rho([r**3,s**3],1); g=[("sphere",(r,),(-d,0,0),(0,0,0),w[0]),("sphere",(s,),(d,0,0),(0,0,0),w[1]),("capsule",(.004,d),(0,0,0),(0,90,0),1e-3)]
    c=sum(np.array(q[2])*q[4] for q in g); g=[(t_,s_,tuple(np.array(o)-c),e,m) for t_,s_,o,e,m in g]; return g,(max(p[0],p[1]) if f=="dumb" else p[2])
LO=dict(box=[.008,.008,.006],cyl=[.008,.006],ball=[.01],L=[.018,.01,.006],T=[.018,.01,.006],dumb=[.008,.008,.016])
HI=dict(box=[.045,.035,.03],cyl=[.035,.035],ball=[.035],L=[.045,.03,.014],T=[.045,.03,.014],dumb=[.026,.026,.035])
def xml(f,q):   # q = mass,x,y,yaw,mu,shape...
    g,h=geoms(f,q[5:]); return f'<content><body pos="{q[1]:.5f} {q[2]:.5f} {h+.001:.5f}" euler="0 0 {q[3]:.3f}"><freejoint/>'+"".join(f'<geom type="{t}" size="{" ".join(f"{v:.5f}" for v in s)}" pos="{" ".join(f"{v:.5f}" for v in o)}" euler="{" ".join(map(str,e))}" mass="{max(m*q[0],1e-4):.5f}" friction="{q[4]:.3f}"/>' for t,s,o,e,m in g)+'</body></content>'
def run(x):
    try: s=Sim(X,parse(x)[0] if x else None); o=[bins(s.probe(c))[0] for c in P]; return None if s.escaped else o
    except Bad: return None
def raw(x): s=Sim(X,parse(x)[0]); return [s.probe(c) for c in P]
def inside(f,p,pts):
    r=np.zeros(len(pts),bool)
    for t,s,o,e,m in geoms(f,p)[0]:
        q=Ro.from_euler("XYZ",e,degrees=True).inv().apply(pts-np.array(o))
        if t=="box": r|=(np.abs(q)<=s).all(1)
        elif t=="sphere": r|=(q**2).sum(1)<=s[0]**2
        elif t=="cylinder": r|=((q[:,:2]**2).sum(1)<=s[0]**2)&(np.abs(q[:,2])<=s[1])
        else: z=np.clip(q[:,2],-s[1],s[1]); r|=(q[:,0]**2+q[:,1]**2+(q[:,2]-z)**2)<=s[0]**2
    return r
def iou(f,p,g,q,n=30):
    L=np.linspace(-.08,.08,54); pts=np.array(np.meshgrid(L,L,L)).reshape(3,-1).T; A=inside(f,p,pts); best=0; rng=np.random.default_rng(0)
    for R in list(Ro.create_group("O"))+list(Ro.random(n*3,random_state=1)): 
        B=inside(g,q,R.apply(pts)); best=max(best,(A&B).sum()/max((A|B).sum(),1))
    return best
def search(pool,E,O,f,rng,n0=80,rounds=10,k=20):
    lo=np.array([.6,-.035,-.035,0,.15]+LO[f]); hi=np.array([1.6,.035,.035,360,.6]+HI[f])
    def ev(Q): return [(1e9 if o is None else float(np.sqrt(np.mean([np.mean(((s-e-t)/w)**2) for s,e,t,w in zip(o,E,O,W)]))),list(map(float,q))) for o,q in zip(pool.map(run,[xml(f,q) for q in Q],chunksize=2),Q)]
    pop=sorted(ev([rng.uniform(lo,hi) for _ in range(n0)]))[:5]
    for g in range(rounds):
        sc=.25*.7**g; pop=sorted(pop+ev([np.clip(np.array(pop[i%5][1])+sc*(hi-lo)*rng.normal(size=len(lo))*(rng.random(len(lo))<.6),lo,hi) for i in range(k)]))[:5]
    return pop[0]
TR={"brick 70x40x24":("box",[.035,.02,.012]),"L":("L",[.035,.02,.01]),"lopsided dumbbell":("dumb",[.022,.012,.028]),"can":("cyl",[.02,.028])}
if __name__=="__main__":
    out={}
    with Pool(4) as pool:
        E=run(None)
        for n,(f,sh) in TR.items():
            rng=np.random.default_rng(len(n)); q=[1.1,.012,-.015,33.,.35]+sh; tx=xml(f,q); t=raw(tx); e=raw('<content/>') if 0 else None
            s=Sim(X,None); em=[s.probe(c) for c in P]; O=[bins(a-b+rng.normal(0,NOISE,a.shape))[0] for a,b in zip(t,em)]
            fl=[bins(a-b)[0] for a,b in zip(t,em)]; print(f"== {n}; truth scores {np.sqrt(np.mean([np.mean(((a-b)/w)**2) for a,b,w in zip(fl,O,W)])):.2f}",flush=True)
            for g in LO:
                m,b=search(pool,E,O,g,rng); print(f"  {g:5s} misfit {m:5.2f} overlap {iou(f,sh,g,b[5:]):.2f} mass {b[0]:.3f} shape(mm) {[round(v*1000,1) for v in b[5:]]}",flush=True); out[n+"/"+g]=(m,b)
    json.dump(out,open("fitshape.json","w"))
