"""Two baselines on the very probes an attempt made, from the noisy torques only.
 fixed: the best single block fixed to the box (mass and position)
 search: random start plus refinement over five families (fixed, ball, cube, cylinder, pendulum), about 120 runs per family.
The search is told the families, one of which is right each time, and gets far more runs than Claude's 25, so it is a strong reference and not a like-for-like opponent.
usage: baseline.py PANDA_XML STATE_DIR CODE..."""
import sys,json,time,numpy as np
from multiprocessing import Pool
from scene import *
LO=dict(fixed=[.03,-.05,-.05,.005],ball=[.03,-.04,-.04,.008,.05],cube=[.03,-.04,-.04,.008,.05,0],cylinder=[.03,-.02,-.02,.008,.01,.05,0],pendulum=[.03,-.03,-.03,.015,.0003,0,.008])
HI=dict(fixed=[1,.05,.05,.075],ball=[1,.04,.04,.034,.8],cube=[1,.04,.04,.03,.8,90],cylinder=[1,.02,.02,.03,.04,.8,180],pendulum=[1,.03,.03,.065,.02,180,.025])
LOG=dict(fixed=[0],ball=[0,3,4],cube=[0,3,4],cylinder=[0,3,4,5],pendulum=[0,3,4,6])
def xml(f,p):
    if f=="fixed": m,x,y,z=p; return f'<content><body pos="{x} {y} {z}"><geom type="sphere" size="0.005" mass="{m}"/></body></content>'
    if f=="ball": m,x,y,r,u=p; return f'<content><body pos="{x} {y} {r+.001}"><freejoint/><geom type="sphere" size="{r}" mass="{m}" friction="{u}"/></body></content>'
    if f=="cube": m,x,y,r,u,h=p; return f'<content><body pos="{x} {y} {r+.001}" euler="0 0 {h}"><freejoint/><geom type="box" size="{r} {r} {r}" mass="{m}" friction="{u}"/></body></content>'
    if f=="cylinder": m,x,y,r,l,u,h=p; return f'<content><body pos="{x} {y} {r+.001}" euler="0 0 {h}"><freejoint/><geom type="cylinder" euler="90 0 0" size="{r} {l}" mass="{m}" friction="{u}"/></body></content>'
    m,x,y,L,d,h,r=p; r=min(r,L-.003,.079-L); return f'<content><body pos="{x} {y} 0.082" euler="0 0 {h}"><joint type="hinge" axis="1 0 0" damping="{d}"/><geom type="sphere" pos="0 0 {-L}" size="{r}" mass="{m}" friction="0.3"/></body></content>'
def run(a):
    X,x,cmds=a
    try: s=Sim(X,parse(x)[0] if x else None); return [bins(s.probe(c))[0] for c in cmds]
    except Bad: return None
def fit(P,X,cmds,E,O,f,r,n0=48,rounds=6,k=12):
    lo,hi,lg=np.array(LO[f],float),np.array(HI[f],float),LOG[f]
    a,b=lo.copy(),hi.copy(); a[lg]=np.log(a[lg]); b[lg]=np.log(b[lg]); w=[NOISE/np.sqrt((200 if c[0] in("tilt","snap") else c[-1]*100)/20) for c in cmds]
    def ev(Q):
        R=[q.copy() for q in Q]
        for q in R: q[lg]=np.exp(q[lg])
        xs=[xml(f,[round(float(v),6) for v in q]) for q in R]
        return [(1e9 if o is None else float(np.sqrt(np.mean([np.mean(((s-e-t)/z)**2) for s,e,t,z in zip(o,E,O,w)]))),x,q) for o,x,q in zip(P.map(run,[(X,x,cmds) for x in xs],chunksize=2),xs,Q)]
    pop=sorted(ev([r.uniform(a,b) for _ in range(n0)]),key=lambda t:t[0])[:4]
    for g in range(rounds):
        sc=.2*.55**g; pop=sorted(pop+ev([np.clip(pop[i%4][2]+sc*(b-a)*r.normal(size=len(a))*(r.random(len(a))<.7),a,b) for i in range(k)]),key=lambda t:t[0])[:4]
    return pop[0][:2]
if __name__=="__main__":
    X,sd=sys.argv[1:3]; out={}
    with Pool(4) as P:
        for code in sys.argv[3:]:
            t=time.time(); A=json.load(open(f"{sd}/mcp/att_{code}.json")); A=A["segs"][0]; cmds=A["cmds"]; E=run((X,None,cmds)); O=[bins(np.array(o))[0] for o in A["obs"]]; r=np.random.default_rng(1)
            F={f:fit(P,X,cmds,E,O,f,r) for f in LO}; b=min(F,key=lambda f:F[f][0]); out[code]=dict(fixed=F["fixed"],search=(b,*F[b]),all={f:round(v[0],2) for f,v in F.items()})
            print(code,out[code]["all"],"best",b,F[b][1],f"{time.time()-t:.0f}s",flush=True)
    json.dump(out,open(f"{sd}/baseline.json","w"))
