"""Which hidden contents give the same torques? Random candidates per family, same 6 probes, compare with truths."""
import sys,time,pickle,numpy as np,mujoco
from multiprocessing import Pool
XML="/tmp/men/mujoco_menagerie/franka_emika_panda/panda.xml"
HOME=np.array([0,0,0,-1.5708,0,1.5708,-0.7853]);H=[.07,.07,.045];T=.004;FL=H[2]-T;G=mujoco.mjtGeom
def qz(t):return np.array([np.cos(t/2),0,0,np.sin(t/2)])
LIE=np.array([np.sqrt(.5),np.sqrt(.5),0,0])
def hexverts(r,h):
    return np.array([[r*np.cos(a),r*np.sin(a),z] for a in np.arange(6)*np.pi/3 for z in(-h,h)]).ravel()
def build(f,p):
    s=mujoco.MjSpec.from_file(XML);s.option.timestep=.001
    b=s.body("hand").add_body(name="crate",pos=[0,0,.16]);mu=p.get("mu",.3);fr=[mu,.002,.0001]
    for i in range(3):
        for g in(-1,1):
            q=[0,0,0];q[i]=g*H[i];z=list(H);z[i]=T
            b.add_geom(type=G.mjGEOM_BOX,pos=q,size=z,mass=.05,friction=fr,contype=2,conaffinity=2)
    if f=="fixed":
        b.add_geom(type=G.mjGEOM_BOX,pos=[p["x"],p["y"],FL-p["h"]],size=[p["s"]]*3,mass=p["m"],contype=0,conaffinity=0)
    elif f=="pend":
        o=b.add_body(name="bob",pos=[0,0,-FL]);o.add_joint(type=mujoco.mjtJoint.mjJNT_HINGE,axis=[np.cos(p["th"]),np.sin(p["th"]),0],damping=p["d"],armature=0)
        o.add_geom(type=G.mjGEOM_SPHERE,pos=[0,0,p["L"]],size=[.012,0,0],mass=p["m"],contype=0,conaffinity=0)
    elif f!="empty":
        o=s.worldbody.add_body(name="c");o.add_freejoint();k=dict(mass=p["m"],friction=fr,contype=2,conaffinity=2,condim=6);r=p["r"]
        if f=="ball":o.add_geom(type=G.mjGEOM_SPHERE,size=[r,0,0],**k)
        if f=="shell":o.add_geom(type=G.mjGEOM_SPHERE,size=[r,0,0],typeinertia=mujoco.mjtGeomInertia.mjINERTIA_SHELL,**k)
        if f=="cube":o.add_geom(type=G.mjGEOM_BOX,size=[r]*3,**k)
        if f=="cyl":o.add_geom(type=G.mjGEOM_CYLINDER,size=[r,p["l"],0],**k)
        if f=="capsule":o.add_geom(type=G.mjGEOM_CAPSULE,size=[r,p["l"],0],**k)
        if f=="hex":
            s.add_mesh(name="hx",uservert=hexverts(r,p["l"]));o.add_geom(type=G.mjGEOM_MESH,meshname="hx",**k)
    while len(s.keys):s.delete(s.keys[0])
    return s.compile()
SEQ=[("t",5,10),("t",4,10),("t",5,-10),("t",4,-10),("t",5,25),("s",4,2.5)]
def sim(a):
    f,p=a;m=build(f,p);d=mujoco.MjData(m);d.qpos[:7]=HOME;d.qpos[7:9]=.02;d.ctrl[:7]=HOME;mujoco.mj_forward(m,d)
    if f in("ball","shell","cube","cyl","capsule","hex"):
        c=d.body("crate");R=c.xmat.reshape(3,3);q=qz(p["h0"])
        if f in("cyl","capsule","hex"):
            r=np.zeros(4);mujoco.mju_mulQuat(r,q,LIE);q=r
        w=np.zeros(4);rq=np.zeros(4);mujoco.mju_mat2Quat(rq,R.ravel().copy());mujoco.mju_mulQuat(w,rq,q)
        a0=m.jnt_qposadr[m.body("c").jntadr[0]];d.qpos[a0:a0+3]=c.xpos+R@np.r_[p["x"],p["y"],FL-p["r"]-.002];d.qpos[a0+3:a0+7]=w
    out=[]
    def go(j,w,n,rec):
        for k in range(n):
            d.ctrl[:7]=HOME;d.ctrl[j]+=w(k*.001);mujoco.mj_step(m,d)
            if rec and k%10==0:out.append(d.qfrc_actuator[:7].copy())
    go(0,lambda t:0,600,False)
    for k,j,v in SEQ:
        if k=="t":
            A=np.radians(v);go(j,lambda t:A*min(t/.6,1),2000,True);go(j,lambda t:A*max(1-t/.6,0),1400,False)
        else:go(j,lambda t:.12*np.sin(2*np.pi*v*t),2000,True);go(j,lambda t:0,1000,False)
    return np.array(out,dtype="f4").reshape(6,200,7)
def rnd(f,rg,**fx):
    u=rg.uniform
    if f=="fixed":p=dict(m=u(.05,.8),x=u(-.05,.05),y=u(-.05,.05),h=u(.005,.05),s=u(.005,.035))
    elif f=="pend":p=dict(m=u(.05,.8),L=u(.02,.065),d=10**u(-3.5,-2),th=u(0,np.pi))
    else:
        p=dict(m=u(.05,.8),r=u(.01,.034),mu=u(.1,.8),h0=u(0,2*np.pi));l=u(.01,.045);p["l"]=min(l,.055-p["r"]) if f=="capsule" else l
        e=.02 if f in("ball","shell","cube") else .008;p["x"],p["y"]=u(-e,e,2)
    p.update(fx);return p
TR={"ball":("ball",dict(m=.3,r=.022,mu=.3)),"cube":("cube",dict(m=.3,r=.02,mu=.3)),"can":("cyl",dict(m=.3,r=.02,l=.025,mu=.3)),
"rod":("capsule",dict(m=.3,r=.0105,l=.047,mu=.3)),"centre":("fixed",dict(m=.3,x=0,y=0,h=.02,s=.02)),"pendulum":("pend",dict(m=.3,L=.04,d=.003,th=.7))}
FAM=["ball","shell","cube","cyl","capsule","hex","fixed","pend"]
if __name__=="__main__":
    t0=time.time();r=np.random.default_rng(5);N=int(sys.argv[1])
    jobs=[("empty",{})];tag=[("e",)]
    for t,(f,fx) in TR.items():
        for i in range(8):jobs.append((f,rnd(f,r,**fx)));tag.append(("truth",t))
    for f in FAM:
        for i in range(N):jobs.append((f,rnd(f,r)));tag.append(("cand",f))
    with Pool(4) as P:res=P.map(sim,jobs,chunksize=4)
    X=np.array(res[1:])-res[0];tag=tag[1:];jobs=jobs[1:];pickle.dump((X,tag,jobs,res[0]),open("x.pkl","wb"))
    print(len(jobs),"sims",round(time.time()-t0),"s")
