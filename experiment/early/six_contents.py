"""SIM-001: can joint torques tell Otto's six 300 g contents apart, and how good is the best fixed pair of probes?
CPU only. usage: six_contents.py <menagerie panda.xml> <trials per content>  [hinge damping] [traces.npz to reuse all but the pendulum]
First half of the trials picks the probe pair, second half scores it."""
import sys, time, itertools, numpy as np, mujoco
from multiprocessing import Pool
XML=sys.argv[1]; N=int(sys.argv[2])
HOME=np.array([0,0,0,-1.5708,0,1.5708,-0.7853])
H=[.07,.07,.045]; T=.004; ZC=.16; M=.30; FLOOR=H[2]-T     # hand +z points down, so the box floor is at +z
DAMP=float(sys.argv[3]) if len(sys.argv)>3 else 3e-3      # pendulum hinge damping, Nm s/rad
IN=np.array([H[0]-T,H[1]-T,FLOOR])                         # inner half sizes
KINDS=["centre","corner","ball","rod","twoballs","pendulum","cube","can","flush"]
G=mujoco.mjtGeom
def quat_z(th): return np.array([np.cos(th/2),0,0,np.sin(th/2)])
def build(kind,mu,rng):
    s=mujoco.MjSpec.from_file(XML); s.option.timestep=.001
    b=s.body("hand").add_body(name="crate",pos=[0,0,ZC])
    fr=[mu,.002,.0001]
    for i in range(3):
        for sg in(-1,1):
            p=[0,0,0]; p[i]=sg*H[i]; z=list(H); z[i]=T
            b.add_geom(type=G.mjGEOM_BOX,pos=p,size=z,mass=.05,friction=fr,contype=2,conaffinity=2)
    free=[]
    def loose(name,mass,**k):
        o=s.worldbody.add_body(name=name); o.add_freejoint(); free.append(name)
        o.add_geom(mass=mass,friction=fr,contype=2,conaffinity=2,condim=6,**k)
    if kind in("centre","corner"):
        c=0 if kind=="centre" else .046
        sx,sy=rng.choice([-1,1],2)
        b.add_geom(type=G.mjGEOM_BOX,pos=[sx*c,sy*c,FLOOR-.02],size=[.02]*3,mass=M,contype=0,conaffinity=0)
    elif kind=="ball": loose("c0",M,type=G.mjGEOM_SPHERE,size=[.022,0,0])
    elif kind=="cube": loose("c0",M,type=G.mjGEOM_BOX,size=[.02]*3)
    elif kind=="can": loose("c0",M,type=G.mjGEOM_CYLINDER,size=[.02,.025,0])
    elif kind=="rod": loose("c0",M,type=G.mjGEOM_CAPSULE,size=[.0105,.047,0])
    elif kind=="twoballs":
        for n in("c0","c1"): loose(n,M/2,type=G.mjGEOM_SPHERE,size=[.0175,0,0])
    elif kind=="pendulum":
        o=b.add_body(name="bob",pos=[0,0,-FLOOR]); th=rng.uniform(0,np.pi)
        o.add_joint(type=mujoco.mjtJoint.mjJNT_HINGE,axis=[np.cos(th),np.sin(th),0],damping=DAMP,armature=0,name="h")
        o.add_geom(type=G.mjGEOM_SPHERE,pos=[0,0,.040],size=[.020,0,0],mass=M,contype=0,conaffinity=0)
    while len(s.keys): s.delete(s.keys[0])
    return s.compile(),free
PROBES={ # joint, waveform(t) rad
 "tilt_fwd":(5,lambda t:.436*min(t/.6,1)), "tilt_back":(5,lambda t:-.436*min(t/.6,1)),
 "tilt_left":(4,lambda t:.436*min(t/.6,1)), "tilt_right":(4,lambda t:-.436*min(t/.6,1)),
 "shake_pitch":(5,lambda t:.12*np.sin(2*np.pi*2.5*t)), "shake_roll":(4,lambda t:.12*np.sin(2*np.pi*2.5*t)),
 "twist":(6,lambda t:.35*np.sin(2*np.pi*2*t))}
def run(a):
    kind,probe,seed=a
    rng=np.random.default_rng(seed); mu=rng.uniform(.15,.5)
    m,free=build(kind,mu,rng); d=mujoco.MjData(m)
    d.qpos[:7]=HOME; d.qpos[7:9]=.02; d.ctrl[:7]=HOME; mujoco.mj_forward(m,d)
    c=d.body("crate"); R=c.xmat.reshape(3,3).copy(); o=c.xpos.copy(); ph=rng.uniform(0,2*np.pi)
    for i,n in enumerate(free):
        a0=m.jnt_qposadr[m.body(n).jntadr[0]]
        if kind=="rod": off=np.r_[rng.uniform(-.008,.008,2),FLOOR-.012]
        elif kind=="twoballs":
            sg=1-2*i; r=rng.uniform(.02,.04); off=np.r_[sg*r*np.cos(ph),sg*r*np.sin(ph),FLOOR-.019]
        else: off=np.r_[rng.uniform(-.03,.03,2),FLOOR-.026]
        d.qpos[a0:a0+3]=o+R@off
        q=quat_z(rng.uniform(0,2*np.pi))
        if kind in("can","rod"):
            r=np.zeros(4); mujoco.mju_mulQuat(r,q,np.array([np.sqrt(.5),np.sqrt(.5),0,0])); q=r
        w=np.zeros(4); rq=np.zeros(4); mujoco.mju_mat2Quat(rq,R.ravel()); mujoco.mju_mulQuat(w,rq,q); d.qpos[a0+3:a0+7]=w
    for _ in range(600): mujoco.mj_step(m,d)
    j,w=PROBES[probe]; out=[]; swing=0.
    for k in range(2000):
        d.ctrl[:7]=HOME; d.ctrl[j]+=w(k*.001); mujoco.mj_step(m,d)
        if k%10==0: out.append(d.qfrc_actuator[:7].copy())
        if kind=="pendulum": swing=max(swing,abs(d.joint("h").qpos[0]))
    ok=all(np.all(np.abs(d.body("crate").xmat.reshape(3,3).T@(d.body(n).xpos-d.body("crate").xpos))<IN) for n in free)
    return np.array(out),ok,swing
def feats(x,mode):
    r=x.reshape(len(x),20,10,7); b=r.mean(2)
    return b.reshape(len(x),-1) if mode=="mean" else np.concatenate([b,r.std(2)],2).reshape(len(x),-1)
if __name__=="__main__":
    from sklearn.ensemble import ExtraTreesClassifier
    from sklearn.metrics import confusion_matrix
    t0=time.time(); P=list(PROBES); jobs=[("flush",p,0) for p in P]          # flush = empty box
    jobs+=[(k,p,1000+i) for k in(["pendulum"] if len(sys.argv)>4 else KINDS[:-1]) for p in P for i in range(N)]
    with Pool(4) as pool: res=pool.map(run,jobs,chunksize=8)
    base={p:res[i][0] for i,p in enumerate(P)}; D={}
    for jb,r in zip(jobs,res): 
        if jb[0]!="flush": D.setdefault(jb[:2],[]).append(r[0]-base[jb[1]])
    D={k:np.array(v) for k,v in D.items()}
    if len(sys.argv)>4:
        old=np.load(sys.argv[4]); D={**{tuple(k.split("__")):old[k] for k in old.files},**D}
    print(f"{len(jobs)} rollouts in {time.time()-t0:.0f}s, escaped/invalid {sum(not r[1] for r in res)}, NaN {sum(np.isnan(r[0]).any() for r in res)}")
    for p in P:
        s=np.degrees([r[2] for jb,r in zip(jobs,res) if jb[:2]==("pendulum",p)])
        print(f"pendulum {p:11s} swing deg median {np.median(s):.0f} max {s.max():.0f}  (bob meets lid at 60)")
    print("\nCheck 1/2: signal size, median over trials of RMS |torque change| Nm, per joint 1..7")
    for k in("centre","corner"):
        for p in P: print(f"  {k:7s}{p:12s}",np.round(np.median(np.sqrt((D[k,p]**2).mean(1)),0),3))
    print("  corner minus centre, tilt end (last 0.5 s mean), median |Nm| per joint")
    for p in P[:4]: print(f"  {p:12s}",np.round(np.median(np.abs(D['corner',p][:,-50:].mean(1)-D['centre',p][:,-50:].mean(1)),0),3))
    h=N//2
    def data(kinds,noise,mode):
        rng=np.random.default_rng(1)
        F={p:feats(np.concatenate([D[k,p] for k in kinds])+rng.normal(0,noise,(len(kinds)*N,200,7)),mode) for p in P}
        return F,np.repeat(kinds,N),np.tile(np.arange(N)<h,len(kinds))
    def score(X,y,tr,te):
        return ExtraTreesClassifier(100,random_state=0,n_jobs=4).fit(X[tr],y[tr]).predict(X[te])
    def cv(X,y,tr):   # 2-fold inside the selection half only
        idx=np.where(tr)[0]; a=idx[::2]; b=idx[1::2]
        return np.mean([(score(X,y,u,v)==y[v]).mean() for u,v in((a,b),(b,a))])
    six=KINDS[:6]; old=["ball","cube","can"]
    for noise in(.02,.1,.3):
        for mode in("mean","mean+std"):
            F,y,tr=data(six,noise,mode); te=~tr
            one={p:(score(F[p],y,tr,te)==y[te]).mean() for p in P}
            sel={q:cv(np.hstack([F[q[0]],F[q[1]]]),y,tr) for q in itertools.combinations(P,2)}
            q=max(sel,key=sel.get); pr=score(np.hstack([F[q[0]],F[q[1]]]),y,tr,te)
            print(f"\nSIX noise {noise} table={mode} chance .17, {te.sum()} held-out trials")
            print("  one probe:",{p:round(float(v),2) for p,v in one.items()})
            print(f"  best fixed pair {q}: held-out {(pr==y[te]).mean():.3f}; pairs range in selection {min(sel.values()):.2f}-{max(sel.values()):.2f}")
            if noise==.1: print("  rows=truth",six); print(confusion_matrix(y[te],pr,labels=six))
    F,y,tr=data(KINDS[:-1],.1,"mean+std")
    q=("tilt_fwd","shake_roll")
    print("\nCheck 3: two-way held-out accuracy at 0.1 Nm (chance .5), one probe each")
    for a,b in(("ball","twoballs"),("ball","rod"),("rod","twoballs"),("centre","corner"),("centre","pendulum"),("ball","cube"),("ball","can"),("cube","can")):
        k=(y==a)|(y==b); print(f"  {a:9s}{b:9s}",{p:round(float((score(F[p],y,tr&k,~tr&k)==y[~tr&k]).mean()),2) for p in P})
    print("\nSmoke-test sets, held-out accuracy per single probe at 0.1 Nm (chance .33)")
    for S in(old,["ball","rod","pendulum"],["corner","ball","pendulum"],["ball","rod","twoballs"]):
        k=np.isin(y,S); print(" ",S,{p:round(float((score(F[p],y,tr&k,~tr&k)==y[~tr&k]).mean()),2) for p in P})
    np.savez_compressed("traces.npz",**{f"{a}__{b}":v.astype("f4") for (a,b),v in D.items()})
