"""Can joint torques alone tell equal-mass contents of a sealed box apart? CPU only.
usage: sealed_box.py <menagerie panda.xml> <trials per class>"""
import sys, time, numpy as np, mujoco
from multiprocessing import Pool
XML=sys.argv[1]; N=int(sys.argv[2])
HOME=np.array([0,0,0,-1.5708,0,1.5708,-0.7853])
H=[.07,.07,.045]; T=.004; ZC=.16      # box half sizes (m), wall, centre below hand
M=.30                                  # every content weighs the same
KINDS=["empty","ball","cube","can","strapped"]
def build(kind,mu,rng):
    s=mujoco.MjSpec.from_file(XML); s.option.timestep=.001
    b=s.body("hand").add_body(name="crate",pos=[0,0,ZC])
    B=mujoco.mjtGeom.mjGEOM_BOX
    for i in range(3):
        for sg in(-1,1):
            p=[0,0,0]; p[i]=sg*H[i]; z=list(H); z[i]=T
            b.add_geom(type=B,pos=p,size=z,mass=.05,friction=[mu,.002,.0001],contype=2,conaffinity=2,group=0)
    if kind=="strapped": b.add_geom(type=B,pos=[0,0,H[2]-T-.02],size=[.02]*3,mass=M,contype=0,conaffinity=0)
    elif kind!="empty":
        o=s.worldbody.add_body(name="content"); o.add_freejoint()
        kw=dict(mass=M,friction=[mu,.002,.0001],contype=2,conaffinity=2,condim=6)
        if kind=="ball": o.add_geom(type=mujoco.mjtGeom.mjGEOM_SPHERE,size=[.022,0,0],**kw)
        if kind=="cube": o.add_geom(type=B,size=[.02]*3,**kw)
        if kind=="can": o.add_geom(type=mujoco.mjtGeom.mjGEOM_CYLINDER,size=[.02,.025,0],**kw)
    s.delete(s.keys[0]) if len(s.keys) else None
    return s.compile()
PROBES={ # joint index, waveform(t) in rad
 "tilt_pitch":(5,lambda t:.45*np.clip(t/.6,0,1)),
 "tilt_roll":(4,lambda t:.45*np.clip(t/.6,0,1)),
 "shake_roll":(4,lambda t:.12*np.sin(2*np.pi*2.5*t)),
 "twist":(6,lambda t:.35*np.sin(2*np.pi*2*t)),
}
def run(a):
    kind,probe,seed,dmu=a
    rng=np.random.default_rng(seed); mu=rng.uniform(.15,.5) if dmu else .3
    m=build(kind,mu,rng); d=mujoco.MjData(m)
    d.qpos[:7]=HOME; d.qpos[7:9]=.02; d.ctrl[:7]=HOME; mujoco.mj_forward(m,d)
    if kind in("ball","cube","can"):
        c=d.body("crate"); R=c.xmat.reshape(3,3)
        a=m.jnt_qposadr[m.body("content").jntadr[0]]
        off=np.array([*rng.uniform(-.03,.03,2),H[2]-T-.03]); d.qpos[a:a+3]=c.xpos+R@off
        th=rng.uniform(0,2*np.pi)
        q=np.array([np.cos(th/2),0,0,np.sin(th/2)])
        if kind=="can":                 # lying on its side, random heading
            r=np.zeros(4); mujoco.mju_mulQuat(r,q,np.array([np.sqrt(.5),np.sqrt(.5),0,0])); q=r
        d.qpos[a+3:a+7]=q
    for _ in range(600): mujoco.mj_step(m,d)
    j,w=PROBES[probe]; out=[]; pen=0
    for k in range(2000):
        d.ctrl[:7]=HOME; d.ctrl[j]=HOME[j]+w(k*.001); mujoco.mj_step(m,d)
        if k%10==0: out.append(d.qfrc_actuator[:7].copy())
    ok=True
    if kind in("ball","cube","can"):
        rel=d.body("crate").xmat.reshape(3,3).T@(d.body("content").xpos-d.body("crate").xpos)
        ok=bool(np.all(np.abs(rel)<H))
    return np.array(out),ok
def feats(tr,noise,rng):
    x=tr+rng.normal(0,noise,tr.shape); x=x[:,[0,1,2,3,4,5,6]]
    b=x.reshape(20,10,7).mean(1); return np.r_[b.ravel(),x.std(0),np.abs(np.diff(b,axis=0)).max(0)]
if __name__=="__main__":
    from sklearn.ensemble import ExtraTreesClassifier
    from sklearn.model_selection import cross_val_predict
    from sklearn.metrics import confusion_matrix
    t0=time.time(); cls=["ball","cube","can","strapped"]; jobs=[];key=[]
    for p in PROBES:
        jobs.append(("empty",p,0,False)); key.append((p,"empty"))
        for c in cls:
            for i in range(N): jobs.append((c,p,1000+i,True)); key.append((p,c))
    with Pool(4) as P: res=P.map(run,jobs,chunksize=4)
    print(f"{len(jobs)} rollouts, {time.time()-t0:.0f}s, escaped: {sum(not r[1] for r in res)}")
    base={k[0]:r[0] for k,r in zip(key,res) if k[1]=="empty"}
    for noise in(.02,.1,.3):
        rng=np.random.default_rng(1); F={}
        for p in PROBES:
            F[p]=np.array([feats(r[0]-base[p],noise,rng) for k,r in zip(key,res) if k[0]==p and k[1]!="empty"])
        y=np.repeat(cls,N); clf=ExtraTreesClassifier(300,random_state=0,n_jobs=4)
        def acc(X,mask): 
            pr=cross_val_predict(clf,X[mask],y[mask],cv=5); return (pr==y[mask]).mean(),pr
        three=y!="strapped"; allm=y!=""
        X=np.hstack(list(F.values()))
        print(f"\nnoise {noise} Nm per joint @100Hz | acc ball/cube/can (chance .33) | all four (chance .25)")
        for n,x in[*F.items(),("ALL PROBES",X)]:
            print(f"  {n:11s} {acc(x,three)[0]:.2f}  {acc(x,allm)[0]:.2f}")
        print(cls); print(confusion_matrix(y,acc(X,allm)[1],labels=cls))
    for p in PROBES:
        for c in cls:
            D=np.array([r[0]-base[p] for k,r in zip(key,res) if k==(p,c)])
            print(p,c,"peak |dtau| j5,j6,j7 median",np.round(np.median(np.abs(D-D[:,:1]).max(1),0)[4:],3))
