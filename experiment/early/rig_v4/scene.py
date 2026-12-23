"""Shared by the truth server and the candidate runner: arm, box, content parser, probe motions. Holds nothing about the hidden contents.
Content is MJCF-like XML in the box frame: origin at the middle of the inside floor, x right, y forward, z up, metres, kg, degrees.
It is parsed here with an allowlist and rebuilt through MjSpec; the text itself never reaches MuJoCo."""
import re, math, xml.etree.ElementTree as ET, numpy as np, mujoco
from probe_snap import check_snap,snap_probe
HOME=np.array([0,0,0,-1.5708,0,1.5708,-0.7853]); H=[.07,.07,.045]; T=.004; ZC=.16; FL=H[2]-T; NOISE=.1; G=mujoco.mjtGeom; J=mujoco.mjtJoint
GE={"sphere":(G.mjGEOM_SPHERE,1),"box":(G.mjGEOM_BOX,3),"cylinder":(G.mjGEOM_CYLINDER,2),"capsule":(G.mjGEOM_CAPSULE,2),"ellipsoid":(G.mjGEOM_ELLIPSOID,3)}
JT={"hinge":J.mjJNT_HINGE,"slide":J.mjJNT_SLIDE,"ball":J.mjJNT_BALL}
OK={"content":set(),"body":{"name","pos","quat","euler"},"freejoint":{"name"},"joint":{"name","type","axis","pos","damping","stiffness","frictionloss","range"},
    "geom":{"name","type","size","pos","quat","euler","mass","friction"}}
TURN=dict(pitch=(5,-75,90),roll=(4,-160,160))   # joint 6 has a limit near -78 degrees from this pose
class Bad(ValueError): pass
FLIP=np.array([0.,1.,0.,0.])            # box frame (z up) seen from the crate frame (z towards the floor)
def rot(q,v): r=np.zeros(3); mujoco.mju_rotVecQuat(r,np.asarray(v,float),np.asarray(q,float)); return r
def mul(a,b): r=np.zeros(4); mujoco.mju_mulQuat(r,np.asarray(a,float),np.asarray(b,float)); return r
def nums(e,k,n,d,lo=-1e3,hi=1e3):
    if k not in e.attrib: return list(d)
    try: v=[float(x) for x in e.attrib[k].split()]
    except ValueError: raise Bad(f"{e.tag} {k}: numbers only")
    if len(v)!=n or not all(math.isfinite(x) and lo<=x<=hi for x in v): raise Bad(f"{e.tag} {k}: needs {n} number(s) between {lo:g} and {hi:g}")
    return v
def quat(e):
    if "quat" in e.attrib:
        q=np.array(nums(e,"quat",4,None)); 
        if np.linalg.norm(q)<1e-6: raise Bad("quat is zero")
        return q/np.linalg.norm(q)
    q=np.array([1.,0,0,0])
    for i,a in enumerate(nums(e,"euler",3,[0,0,0])):
        a=math.radians(a); h=np.zeros(4); h[0]=math.cos(a/2); h[i+1]=math.sin(a/2); q=mul(q,h)
    return q
def parse(txt):
    if len(txt)>6000: raise Bad("XML too long (6000 characters at most)")
    if re.search(r"<[!?]",txt): raise Bad("no declarations, comments or processing instructions")
    try: r=ET.fromstring(txt)
    except ET.ParseError as x: raise Bad(f"not valid XML: {x}")
    if r.tag!="content": raise Bad("the root element must be <content>")
    cnt=dict(body=0,geom=0,joint=0); tot=[0.]
    def geom(e):
        cnt["geom"]+=1; t=e.get("type","sphere")
        if t not in GE: raise Bad("geom type: "+", ".join(GE))
        m=nums(e,"mass",1,[-1],1e-4,20)[0]
        if m<0: raise Bad("every geom needs a mass in kg")
        tot[0]+=m; return dict(type=t,size=nums(e,"size",GE[t][1],[-1]*GE[t][1],.0005,.2),pos=nums(e,"pos",3,[0]*3,-.2,.2),quat=quat(e),mass=m,mu=nums(e,"friction",1,[.3],0,3)[0])
    def body(e,depth):
        cnt["body"]+=1
        if depth>4: raise Bad("bodies nested too deep")
        b=dict(pos=nums(e,"pos",3,[0]*3,-.2,.2),quat=quat(e),free=False,joints=[],geoms=[],kids=[])
        for c in e:
            chk(c)
            if c.tag=="freejoint":
                if depth: raise Bad("freejoint only on a top-level body")
                b["free"]=True
            elif c.tag=="joint":
                cnt["joint"]+=1; t=c.get("type","hinge")
                if t not in JT: raise Bad("joint type: "+", ".join(JT)+" (or a <freejoint/>)")
                ax=nums(c,"axis",3,[0,0,1])
                if np.linalg.norm(ax)<1e-6: raise Bad("joint axis is zero")
                b["joints"].append(dict(type=t,axis=ax,pos=nums(c,"pos",3,[0]*3,-.2,.2),damping=nums(c,"damping",1,[0],0,10)[0],stiffness=nums(c,"stiffness",1,[0],0,1e3)[0],
                    fl=nums(c,"frictionloss",1,[0],0,10)[0],range=nums(c,"range",2,[0,0],-360,360) if "range" in c.attrib else None))
            elif c.tag=="geom": b["geoms"].append(geom(c))
            elif c.tag=="body": b["kids"].append(body(c,depth+1))
            else: raise Bad(f"<{c.tag}> not allowed inside a body")
        if b["free"] and b["joints"]: raise Bad("a body has either a freejoint or joints, not both")
        if len(b["joints"])>3: raise Bad("at most 3 joints on a body")
        if (b["free"] or b["joints"]) and not b["geoms"]: raise Bad("a body that can move needs a geom")
        return b
    def chk(e):
        if e.tag not in OK: raise Bad(f"<{str(e.tag)[:20]}> is not allowed; use body, geom, joint, freejoint")
        x=set(e.attrib)-OK[e.tag]
        if x: raise Bad(f"{e.tag}: attribute {sorted(x)[0][:20]} is not allowed; allowed: "+", ".join(sorted(OK[e.tag])))
        if e.tag in("geom","joint","freejoint") and len(e): raise Bad(f"{e.tag} takes no children")
    chk(r); bs=[]
    for c in r:
        if c.tag!="body": raise Bad("<content> holds <body> elements only")
        chk(c); bs.append(body(c,0))
    if cnt["body"]>8 or cnt["geom"]>16: raise Bad("at most 8 bodies and 16 geoms")
    if tot[0]>20: raise Bad("total mass over 20 kg")
    return bs,tot[0]
class Sim:
    """The arm holding the box with the given content (None: empty). State carries over between probes."""
    def __init__(self,xml,content):
        s=mujoco.MjSpec.from_file(xml); s.option.timestep=.001; self.free=[]; k=[0]
        b=s.body("hand").add_body(name="crate",pos=[0,0,ZC])
        for i in range(3):
            for g in(-1,1):
                p=[0,0,0]; p[i]=g*H[i]; z=list(H); z[i]=T
                b.add_geom(name=f"wall{i}{g}",type=G.mjGEOM_BOX,pos=p,size=z,mass=.05,friction=[.3,.002,.0001],contype=2,conaffinity=2)
        def fill(o,c,pair):
            for q in c["geoms"]:
                k[0]+=1; n=f"g{k[0]}"; fr=[q["mu"],.002,.0001]
                # priority 1: the content's own friction is what counts against the walls
                o.add_geom(name=n,type=GE[q["type"]][0],size=(q["size"]+[0,0])[:3],pos=q["pos"],quat=q["quat"],mass=q["mass"],friction=fr,priority=1,condim=6,contype=2,conaffinity=2)
                if pair:           # parent-child contacts are filtered by default, so a jointed body would pass through the walls
                    for i in range(3):
                        for g in(-1,1): s.add_pair(name=f"{n}w{i}{g}",geomname1=n,geomname2=f"wall{i}{g}",condim=6,friction=[fr[0],fr[0],fr[1],fr[2],fr[2]])
            for j in c["joints"]:
                a=dict(type=JT[j["type"]],axis=j["axis"],pos=j["pos"],damping=[j["damping"],0,0],stiffness=[j["stiffness"],0,0],frictionloss=j["fl"],armature=0)
                if j["range"] and j["type"]!="ball":
                    a.update(limited=True,range=[math.radians(x) for x in j["range"]] if j["type"]=="hinge" else j["range"])
                o.add_joint(**a)
            for x in c["kids"]:
                k[0]+=1; fill(o.add_body(name=f"b{k[0]}",pos=x["pos"],quat=x["quat"]),x,False)
        loose=[]
        for c in content or []:
            k[0]+=1; n=f"b{k[0]}"; p=rot(FLIP,c["pos"])+[0,0,FL]; q=mul(FLIP,c["quat"])
            if c["free"]:
                o=s.worldbody.add_body(name=n); o.add_freejoint(); loose.append((n,p,q)); self.free.append(n); fill(o,c,False)
            else: fill(b.add_body(name=n,pos=p,quat=q),c,bool(c["joints"]))
        del fill   # it refers to itself, which would keep every compiled arm in memory
        while len(s.keys): s.delete(s.keys[0])
        try: self.m=m=s.compile()
        except Exception as x: raise Bad("the simulator could not build this content: "+str(x).splitlines()[0][:160])
        self.d=d=mujoco.MjData(m); d.qpos[:7]=HOME; d.qpos[7:9]=.02; d.ctrl[:7]=HOME; mujoco.mj_forward(m,d)
        R=d.body("crate").xmat.reshape(3,3).copy(); o=d.body("crate").xpos.copy(); rq=np.zeros(4); mujoco.mju_mat2Quat(rq,R.ravel())
        for n,p,q in loose: a=m.jnt_qposadr[m.body(n).jntadr[0]]; d.qpos[a:a+3]=o+R@p; d.qpos[a+3:a+7]=mul(rq,q)
        self.states=[]; self.escaped=False; self.go([(7,None,.6)],False)
    def go(self,segs,rec):
        """segs: (joint, offset function of time or None, seconds)"""
        m,d=self.m,self.d; out=[]
        for j,w,dur in segs:
            for k in range(int(round(dur*1000))):
                d.ctrl[:7]=HOME
                if w: d.ctrl[j]+=w(k*.001)
                mujoco.mj_step(m,d)
                if k%10==0:
                    if rec: out.append(d.qfrc_actuator[:7].copy())
                    self.states.append(np.r_[d.time,d.qpos,d.qvel])
        if d.warning.number.any() or not np.isfinite(d.qpos).all(): raise Bad("the simulation became unstable with this content")
        c=d.body("crate"); R=c.xmat.reshape(3,3)
        for n in self.free: self.escaped|=bool(np.any(np.abs(R.T@(d.body(n).xpos-c.xpos))>np.array([H[0],H[1],H[2]])))
        return np.array(out)
    def probe(self,c):
        rec,back=motion(c); tr=self.go(rec,True); self.go(back,False); return tr
def motion(c):
    k=c[0]
    if k=="tilt":
        j,g={"forward":(5,1),"back":(5,-1),"left":(4,1),"right":(4,-1)}[c[1]]; a=g*math.radians(c[2])
        return [(j,lambda t:a*min(t/.6,1),2.)],[(j,lambda t:a*max(1-t/.6,0),1.4)]
    if k=="shake":
        j={"pitch":5,"roll":4}[c[1]]; return [(j,lambda t:.12*math.sin(2*math.pi*c[2]*t),c[3])],[(j,None,1.)]
    if k=="turn":
        j=TURN[c[1]][0]; a=math.radians(c[2]); up=max(1.5,abs(a)/2.8*2.); f=lambda t:a*(.5-.5*math.cos(math.pi*min(t/up,1)))
        return [(j,f,round(up+1.5,1))],[(j,lambda t:a-f(t),round(up+1.,1))]
    if k=="twist": return [(6,lambda t:.35*math.sin(2*math.pi*c[1]*t),c[2])],[(6,None,1.)]
    if k=="snap": j,w,back=snap_probe(c[1],c[2]); return [(j,w,2.)],[(j,back,1.4)]
    raise Bad("unknown probe")
def check(c):
    def num(v,lo,hi,n):
        try: v=float(v)
        except (TypeError,ValueError): raise Bad(f"{n} must be a number")
        if not lo<=v<=hi: raise Bad(f"{n} must be between {lo} and {hi}")
        return v
    c=[str(x) for x in c]; n=len(c)
    if n==3 and c[0]=="tilt":
        if c[1] not in("forward","back","left","right"): raise Bad("tilt direction: forward, back, left or right")
        return ["tilt",c[1],num(c[2],1,25,"degrees")]
    if n==4 and c[0]=="shake":
        if c[1] not in("pitch","roll"): raise Bad("shake axis: pitch or roll")
        return ["shake",c[1],num(c[2],.5,3,"hz"),num(c[3],.5,2,"seconds")]
    if n==3 and c[0]=="turn":
        if c[1] not in TURN: raise Bad("turn axis: pitch or roll")
        v=num(c[2],*TURN[c[1]][1:],"degrees")
        if abs(v)<25: raise Bad("turn: at least 25 degrees either way; use tilt for less")
        return ["turn",c[1],v]
    if n==3 and c[0]=="twist": return ["twist",num(c[1],.5,2,"hz"),num(c[2],.5,2,"seconds")]
    if n==3 and c[0]=="snap":
        try: return ["snap",*check_snap(c[1],c[2])]
        except ValueError as x: raise Bad(str(x))
    raise Bad("probes: 'turn AXIS DEGREES', 'tilt DIRECTION DEGREES', 'shake AXIS HZ SECONDS', 'twist HZ SECONDS', 'snap AXIS DEGREES'")
def bins(tr,n=20):
    e=np.linspace(0,len(tr),n+1).astype(int); return np.array([tr[a:b].mean(0) for a,b in zip(e[:-1],e[1:])]),np.array([tr[a:b].std(0) for a,b in zip(e[:-1],e[1:])]),e
def table(tr,spread=True):
    m,s,e=bins(tr); L=["t(s)  "+" ".join(f"joint{j+1}".center(13 if spread else 7) for j in range(7))]
    for i in range(20): L.append(f"{(e[i]+e[i+1])/200:4.2f}  "+" ".join(f"{v:+.2f} ({u:.2f})" if spread else f"{v:+.2f}  " for v,u in zip(m[i],s[i])))
    return "\n".join(L)
