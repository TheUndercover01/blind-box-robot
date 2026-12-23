"""3D overlap of two contents, position and heading ignored: intersection over union of the heaviest top-level body, centred on its volume, best of many rotations."""
import numpy as np
from scipy.stats import qmc
from scipy.spatial.transform import Rotation as Ro
from scene import rot,mul
_S=qmc.Sobol(3,seed=1).random_base2(17)
def heavy(b): return sum(g["mass"] for g in b["geoms"])+sum(map(heavy,b["kids"]))
def prims(b):
    out=[]
    def go(c,p,q,top):
        if not top: p=p+rot(q,c["pos"]); q=mul(q,c["quat"])
        for g in c["geoms"]: out.append((g["type"],g["size"],p+rot(q,g["pos"]),mul(q,g["quat"])))
        for k in c["kids"]: go(k,p,q,False)
    go(b,np.zeros(3),np.array([1.,0,0,0]),True); return out
def inside(P,pts):
    r=np.zeros(len(pts),bool)
    for t,s,p,q in P:
        x=Ro.from_quat([q[1],q[2],q[3],q[0]]).inv().apply(pts-p)
        if t=="box": r|=(np.abs(x)<=s).all(1)
        elif t=="sphere": r|=(x**2).sum(1)<=s[0]**2
        elif t=="ellipsoid": r|=((x/np.array(s))**2).sum(1)<=1
        elif t=="cylinder": r|=((x[:,:2]**2).sum(1)<=s[0]**2)&(np.abs(x[:,2])<=s[1])
        else: z=np.clip(x[:,2],-s[1],s[1]); r|=x[:,0]**2+x[:,1]**2+(x[:,2]-z)**2<=s[0]**2
    return r
def cloud(P,n=17):
    """Evenly spread random-like points inside the shape, and its volume. A plain grid lines up with flat faces and misjudges volume."""
    lo=np.min([p-np.linalg.norm(s) for _,s,p,_ in P],0); hi=np.max([p+np.linalg.norm(s) for _,s,p,_ in P],0); g=lo+(hi-lo)*_S[:2**n]; c=g[inside(P,g)]; return c,len(c)/2**n*float(np.prod(hi-lo))
def hull(a,b):
    """Same overlap, for the convex hulls: outer size and proportions, hollows ignored."""
    from scipy.spatial import Delaunay; Q=[]
    for c in(a,b): p=cloud(prims(max(c,key=heavy)))[0]; h=Delaunay(p[:6000]); lo,hi=p.min(0),p.max(0); g=lo+(hi-lo)*_S[:2**14]; g=g[h.find_simplex(g)>=0]; Q.append((h,g,len(g)/2**14*float(np.prod(hi-lo))))
    (ha,ca,va),(hb,cb,vb)=Q; ma,mb=ca.mean(0),cb.mean(0); X=(ca-ma)[:2500]; rng=np.random.default_rng(0)
    f=lambda R:(lambda i:i/(va+vb-i))((hb.find_simplex(R.apply(X)+mb)>=0).mean()*va)
    top=sorted([(f(R),R) for R in list(Ro.create_group("O"))+list(Ro.random(120,random_state=1))],key=lambda t:-t[0])[:4]
    for sc in(.25,.1,.04): top=sorted(top+[(f(q),q) for _,R in top for q in [Ro.from_rotvec(rng.normal(size=3)*sc)*R for _ in range(12)]],key=lambda t:-t[0])[:4]
    return float(top[0][0])
def iou(a,b):
    """a, b: parsed contents"""
    A,B=[prims(max(c,key=heavy)) for c in(a,b)]; (ca,va),(cb,vb)=cloud(A),cloud(B)
    if not len(ca) or not len(cb): return 0.
    ma,mb=ca.mean(0),cb.mean(0); rng=np.random.default_rng(0); X=ca-ma
    if len(X)>4000: X=X[rng.choice(len(X),4000,False)]
    f=lambda R: (lambda i: i/(va+vb-i))(inside(B,R.apply(X)+mb).mean()*va)
    C=[(f(R),R) for R in list(Ro.create_group("O"))+list(Ro.random(250,random_state=1))]; top=sorted(C,key=lambda t:-t[0])[:4]
    for sc in(.25,.12,.05,.02):
        top=sorted(top+[(f(q),q) for _,R in top for q in [Ro.from_rotvec(rng.normal(size=3)*sc)*R for _ in range(20)]],key=lambda t:-t[0])[:4]
    return float(top[0][0])
