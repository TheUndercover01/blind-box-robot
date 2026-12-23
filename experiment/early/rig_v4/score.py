"""Score submitted candidates against the revealed truth. usage: score.py PANDA_XML STATE_DIR
Rules fixed before any attempt. Main body = the heaviest top-level body, children included.
Motion, measured in simulation on the submitted model alone:
 ball truth: main body is loose, and in a 5 degree tilt it travels over 10 mm and turns by at least half of travel / its height above the floor (rolling, not sliding)
 pendulum truth: main body is jointed to the box; in a 15 degree tilt with its own damping it turns by at least 5 degrees; and with joint damping and friction loss set to zero in both models its swing period is within 20% of the true one
 (damping is zeroed because some true pendulums die down too fast to time)
Mass: total within 10%. Pass = both. Held-out: after the attempt's own probes, tilt right 12 then shake pitch 2.2 Hz 2 s; misfit of each against the truth plus fresh noise.
 (The shake is there because a stuck pendulum and a swinging one give almost the same torques in a slow tilt.)"""
import sys,json,numpy as np,mujoco
from scene import *
from shape import iou,hull
import re
HO=[["turn","roll",60.],["shake","pitch",2.2,2.]]
def misfit(p,o):
    n=len(o)/20; return float(np.sqrt((((bins(p)[0]-bins(o)[0])/(NOISE/np.sqrt(n)))**2).mean()))
def heavy(b): return sum(g["mass"] for g in b["geoms"])+sum(map(heavy,b["kids"]))
def com(b):   # box-frame-ish centre of mass at rest pose
    S=np.zeros(3); M=0
    def go(c,p,q):
        nonlocal S,M
        p=p+rot(q,c["pos"]); q=mul(q,c["quat"])
        for g in c["geoms"]: S+=g["mass"]*(p+rot(q,g["pos"])); M+=g["mass"]
        for k in c["kids"]: go(k,p,q)
    for c in b: go(c,np.zeros(3),np.array([1.,0,0,0]))
    return S/max(M,1e-9)
def rel(s,n):
    d=s.d; c=d.body("crate"); R=c.xmat.reshape(3,3); o=d.body(n); return R.T@(o.xipos-c.xpos),R.T@o.xmat.reshape(3,3)
def trace_main(xml,b,cmd,undamped=False):
    s=Sim(xml,b)
    if undamped: s.m.dof_damping[9:]=0; s.m.dof_frictionloss[9:]=0
    i=max(range(len(b)),key=lambda k:heavy(b[k])); k=0; names=[s.m.body(j).name for j in range(s.m.nbody)]
    # top-level bodies keep document order among loose ones and among attached ones
    tops=[n for n in names if n.startswith("b")]; byo=sorted(tops,key=lambda n:int(n[1:])); pos=0
    def size(c): return len(c["geoms"])+sum(1+size(k) for k in c["kids"])
    for j in range(i): pos+=1+size(b[j])
    n=f"b{pos+1}"; P=[]; a,z=motion(cmd); m,d=s.m,s.d
    for j,w,dur in a+z:
        for t in range(int(dur*1000)):
            d.ctrl[:7]=HOME
            if w: d.ctrl[j]+=w(t*.001)
            mujoco.mj_step(m,d)
            if t%5==0: P.append(rel(s,n))
    return b[i],P
def roll(xml,b):
    best=(0,0)
    for dr in("forward","back","left","right"):
        c,P=trace_main(xml,b,["tilt",dr,5.])
        if not c["free"]: return False,"attached or fixed"
        tr=np.linalg.norm([p[0][:2]-P[0][0][:2] for p in P],axis=1).max(); an=max(np.arccos(np.clip((np.trace(P[0][1].T@p[1])-1)/2,-1,1)) for p in P); h=max(FL-P[0][0][2],.003)
        best=max(best,(tr,min(an/(min(tr/h,np.pi)+1e-9),9)))
    return bool(best[0]>.01 and best[1]>.5),f"travel {best[0]*1000:.0f} mm, turn ratio {best[1]:.2f}"
def swing(xml,b):
    best=(0,None); turn=0
    for dr in("forward","left"):
        c,P=trace_main(xml,b,["tilt",dr,15.])
        if c["free"] or not c["joints"]: return 0,None
        turn=max(turn,max(np.degrees(np.arccos(np.clip((np.trace(P[0][1].T@p[1])-1)/2,-1,1))) for p in P))
        c,P=trace_main(xml,b,["tilt",dr,15.],True)
        q=np.array([p[0][:2] for p in P[120:400]]); q-=q[-60:].mean(0); u=np.linalg.svd(q,full_matrices=False)[2][0]; x=q@u
        x=np.where(np.abs(x)<2e-5,0,x); sg=np.sign(x); ix=[i for i in range(1,len(x)) if sg[i]*sg[i-1]<0]; amp=np.abs(x).max()
        if len(ix)>=2 and amp>best[0]: best=(amp,(round(float(turn),1),round(2*.005*float(np.mean(np.diff(ix))),3)))
    return best[1] or (0,None)
from objects import NAMES
def named(kind,name): return any(re.search(r'\b'+re.escape(n)+r's?\b',name.lower()) for n in NAMES[kind])
def score(xml,truth,sub,cmds,seed,name):
    """Match: the right everyday name and total mass within 10%. 3D overlap, plain and of the outer hulls, is reported but not required, because thin hollow walls can hardly overlap."""
    T,mt=parse(truth["xml"]); C,mc=parse(sub); s=[Sim(xml,T),Sim(xml,C),Sim(xml,None)]
    loose=bool(max(C,key=heavy)["free"]); ov=iou(T,C); hu=hull(T,C); H=[[],[]]
    for c in cmds:
        for x in s: x.probe(c)
    for k,c in enumerate(HO):
        h=[x.probe(c) for x in s]; o=h[0]-h[2]+np.random.default_rng([seed,99,k]).normal(0,NOISE,h[0].shape)
        for l,p in zip(H,(h[1]-h[2],h[0]-h[2])): l.append(round(misfit(p,o),2))
    mk=bool(abs(mc/mt-1)<=.1); return dict(motion=loose,name=name,name_ok=named(truth['kind'],name),overlap=round(ov,3),hull=round(hu,3),mass_true=round(mt,4),mass=round(mc,4),mass_ok=mk,heldout=H[0],heldout_floor=H[1],passed=bool(named(truth['kind'],name) and mk))
if __name__=="__main__":
    X,sd=sys.argv[1:3]; tr={r["code"]:r for r in json.load(open(f"{sd}/truth.json"))["rows"]}; L=[json.loads(l) for l in open(f"{sd}/truth_log.jsonl")]
    for l in L:
        if "submit" in l:
            r=tr[l["code"]]; print(l["code"],r["box"],r["kind"],json.dumps(score(X,r,l["submit"],[k["cmd"] for k in L if k["code"]==l["code"] and "cmd" in k],r["seed"])),"conf",l["confidence"])
